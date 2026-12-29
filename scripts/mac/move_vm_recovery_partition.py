#!/usr/bin/env python3
"""Moves the recovery partition of a stopped tart VM to the end of its disk, so that the macOS partition can grow.

Cirrus Labs' images put the recovery partition right after the macOS one. `tart set --disk-size` adds the new space
behind both, SIP does not let the VM delete the recovery partition, and so `diskutil apfs resizeContainer` has nothing
to grow into: an update of macOS inside the VM then stops for want of space (agent-rules/test-environment.md).

  python3 -I scripts/mac/move_vm_recovery_partition.py --vm <name>            # only reads, and says what it would do
  python3 -I scripts/mac/move_vm_recovery_partition.py --vm <name> --write    # moves it

Take a clone first (`tart clone`): this writes the partition table of the VM's disk. The data is copied and compared
before the table changes, so a run that stops half way leaves the old table, which still points at the old place.
While it writes, it holds the lock of the shared VMs (ntk_vm_lock.py) and the lock `tart run` takes on the VM's
config.json, so the VM cannot start (measured with tart 2.30.1, 2026-12-30).
Python 3, the standard library only.
"""
import argparse
import contextlib
import fcntl
import json
import os
import pathlib
import pwd
import re
import struct
import subprocess
import sys
import uuid
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ntk_vm_lock  # noqa: E402

RECOVERY = "52637672-7900-11AA-AA11-00306543ECAC"  # Apple_APFS_Recovery
CHUNK = 1 << 20
HEADER = "<8sIIIIQQQQ16sQIII"
HEADER_SIZE = struct.calcsize(HEADER)


class DiskError(Exception):
    """The disk is not of the form this knows; nothing was written."""


class Disk:
    """A raw disk with a GUID partition table."""

    def __init__(self, handle):
        self.file = handle
        self.size = os.fstat(handle.fileno()).st_size
        self.sector = next((s for s in (512, 4096) if self.read(s, 8) == b"EFI PART"), None)
        if self.sector is None:
            raise DiskError("no GUID partition table")
        self.primary, first = self._header(1)
        if first[6] != self.size // self.sector - 1:
            raise DiskError("the backup table is not at the end of the disk: start the VM once, run "
                            "`yes | sudo diskutil repairDisk disk0` in it and stop it")
        self.backup, last = self._header(first[6])
        self.first, self.last = first, last
        self.entry_size, count = first[12], first[11]
        self.table = bytearray(self.read(first[10] * self.sector, count * self.entry_size))
        if zlib.crc32(self.table) != first[13] or self.table != self.read(last[10] * self.sector, len(self.table)):
            raise DiskError("the two copies of the partition table differ")
        # Header, table, the partitions, table, header: only then does writing one copy leave the other whole.
        room = -(-len(self.table) // self.sector)
        if not (2 <= first[10] and first[10] + room <= first[7] <= first[8] < last[10]
                and last[10] + room <= first[6] and first[7:9] == last[7:9]):
            raise DiskError("the partition tables are not where they should be")
        before = first[7] - 1
        for start, end, _, _ in self.partitions():
            if not before < start <= end <= first[8]:
                raise DiskError("the partitions overlap or lie outside the usable sectors")
            before = end

    def read(self, offset, length):
        self.file.seek(offset)
        return self.file.read(length)

    def _header(self, lba):
        raw = bytearray(self.read(lba * self.sector, self.sector))
        fields = struct.unpack(HEADER, raw[:HEADER_SIZE])
        if fields[0] != b"EFI PART" or not HEADER_SIZE <= fields[2] <= self.sector:
            raise DiskError(f"no partition table header at {lba}")
        checked = bytearray(raw[:fields[2]])
        checked[16:20] = bytes(4)
        if zlib.crc32(checked) != fields[3]:
            raise DiskError(f"the checksum of the header at {lba} is wrong")
        return raw, fields

    def partitions(self):
        """[(first sector, last sector, index, type)] in the order they lie on the disk."""
        found = []
        for index in range(len(self.table) // self.entry_size):
            entry = self.table[index * self.entry_size:(index + 1) * self.entry_size]
            if any(entry[:16]):
                start, end = struct.unpack("<QQ", entry[32:48])
                found.append((start, end, index, str(uuid.UUID(bytes_le=bytes(entry[:16]))).upper()))
        return sorted(found)

    def plan(self):
        """(old first sector, new first sector, sectors, index), or None when it is at the end already."""
        parts = self.partitions()
        if not parts or parts[-1][3] != RECOVERY:
            raise DiskError("the last partition is not the recovery partition")
        start, end, index, _ = parts[-1]
        length, align = end - start + 1, CHUNK // self.sector
        new = (self.first[8] + 1 - length) // align * align
        if new <= start:
            return None
        if new <= end:
            raise DiskError("the free space behind the recovery partition is smaller than the partition: make the "
                            "disk larger (`tart set <VM> --disk-size`)")
        return start, new, length, index

    def move(self, plan):
        start, new, length, index = plan
        spans = [(offset, min(CHUNK, length * self.sector - offset)) for offset in range(0, length * self.sector, CHUNK)]
        for offset, size in spans:
            data = self.read(start * self.sector + offset, size)
            # A span that is zero in both places is not written, so that the file stays sparse.
            if data != self.read(new * self.sector + offset, size):
                self.file.seek(new * self.sector + offset)
                self.file.write(data)
        self._sync()
        for offset, size in spans:
            if self.read(start * self.sector + offset, size) != self.read(new * self.sector + offset, size):
                raise DiskError("the copy differs from the original; the partition table was not changed")
        at = index * self.entry_size
        self.table[at + 32:at + 48] = struct.pack("<QQ", new, new + length - 1)
        # The backup first: at every moment one whole table is on the disk.
        for raw, fields, lba in ((self.backup, self.last, self.first[6]), (self.primary, self.first, 1)):
            raw[88:92] = struct.pack("<I", zlib.crc32(self.table))
            raw[16:20] = bytes(4)
            raw[16:20] = struct.pack("<I", zlib.crc32(bytes(raw[:fields[2]])))
            self.file.seek(fields[10] * self.sector)
            self.file.write(self.table)
            self.file.seek(lba * self.sector)
            self.file.write(raw)
            self._sync()

    def _sync(self):
        self.file.flush()
        os.fsync(self.file.fileno())


def vm_state(name):
    """The state tart gives the VM (`stopped`, `running`, `suspended`), or None when there is no such local VM."""
    listed = subprocess.run(["tart", "list", "--source", "local", "--format", "json"],
                            capture_output=True, text=True, check=True)
    return next((vm.get("State") for vm in json.loads(listed.stdout) if vm.get("Name") == name), None)


@contextlib.contextmanager
def kept_stopped(folder, lock_path):
    """Nobody else of the shared VMs runs, and tart cannot start this one (`tart run` locks its config.json)."""
    with ntk_vm_lock.held("native-toolkit", f"move-recovery-{os.getpid()}", lock_path):
        with open(folder / "config.json", "r+b") as config:
            try:
                fcntl.lockf(config, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise DiskError("tart uses the VM; it must be stopped") from None
            yield


def main(argv=None, home=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vm", required=True)
    parser.add_argument("--write", action="store_true", help="move it; without this, only read")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.vm):
        parser.error("not a name of a VM")
    state = vm_state(args.vm)
    if state != "stopped":
        print(f"Error: {args.vm} is {state or 'not a local VM'}; it must be stopped", file=sys.stderr)
        return 1
    tart = pathlib.Path(home or pwd.getpwuid(os.getuid()).pw_dir) / ".tart"
    folder = tart / "vms" / args.vm
    try:
        with kept_stopped(folder, tart / "ntk-vm.lock") if args.write else contextlib.nullcontext(), \
                open(folder / "disk.img", "r+b" if args.write else "rb") as handle:
            disk = Disk(handle)
            for start, end, _, kind in disk.partitions():
                print(f"{kind} {start}-{end} {(end - start + 1) * disk.sector / 1e9:.2f} GB")
            plan = disk.plan()
            if plan is None:
                print("the recovery partition is at the end already: nothing to do")
                return 0
            print(f"the recovery partition: {plan[0]} -> {plan[1]}")
            if not args.write:
                print("nothing was written (--write moves it)")
                return 0
            disk.move(plan)
            Disk(handle).plan()  # both tables are read and checked again
    except (DiskError, ntk_vm_lock.Busy, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print("moved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
