#!/usr/bin/env python3
"""move_vm_recovery_partition.py on small disks made here, and with a fake tart. No VM is touched."""
import contextlib
import fcntl
import io
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
import zlib
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import move_vm_recovery_partition as mover  # noqa: E402

APFS = "7C3457EF-0000-11AA-AA11-00306543ECAC"
MIB = 1 << 20


def make_disk(path, parts, mib=16, sector=512, backup_table=None):
    """A disk of `mib` MiB with [(type, first MiB, MiB)]; each partition is filled with its own bytes."""
    sectors, count, size = mib * MIB // sector, 128, 128
    table = bytearray(count * size)
    image = bytearray(mib * MIB)
    for index, (kind, start, length) in enumerate(parts):
        first = start * MIB // sector
        table[index * size:index * size + 48] = uuid.UUID(kind).bytes_le + uuid.uuid4().bytes + \
            struct.pack("<QQ", first, first + length * MIB // sector - 1)
        image[start * MIB:(start + length) * MIB] = bytes([index + 1, 0, 7, 9]) * (length * MIB // 4)
    room = len(table) // sector
    for lba, other, at in ((1, sectors - 1, 2), (sectors - 1, 1, backup_table or sectors - 1 - room)):
        header = bytearray(struct.pack(mover.HEADER, b"EFI PART", 0x10000, 92, 0, 0, lba, other, 2 + room,
                                       sectors - 2 - room, bytes(16), at, count, size, zlib.crc32(table)))
        header[16:20] = struct.pack("<I", zlib.crc32(header))
        image[lba * sector:lba * sector + 92] = header
        image[at * sector:at * sector + len(table)] = table
    path.write_bytes(image)


class Move(unittest.TestCase):
    PARTS = [(APFS, 1, 4), (mover.RECOVERY, 5, 2)]

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = pathlib.Path(folder.name)
        self.image = self.home / ".tart" / "vms" / "vm-1" / "disk.img"
        self.image.parent.mkdir(parents=True)
        (self.image.parent / "config.json").write_text("{}")
        make_disk(self.image, self.PARTS)
        self.state = "stopped"

    def run_it(self, *options):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(mover, "vm_state", lambda name: self.state), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mover.main(["--vm", "vm-1", *options], home=self.home)
        return code, out.getvalue() + err.getvalue()

    def layout(self):
        with open(self.image, "rb") as handle:
            disk = mover.Disk(handle)
            return [(kind, disk.read(start * disk.sector, (end - start + 1) * disk.sector), end)
                    for start, end, _, kind in disk.partitions()], disk.first[8]

    def test_without_write_nothing_changes(self):
        before = self.image.read_bytes()
        code, text = self.run_it()
        self.assertEqual((code, self.image.read_bytes() == before), (0, True), text)
        self.assertIn("nothing was written", text)

    def test_the_partition_goes_to_the_end_with_its_data(self):
        for sector in (512, 4096):
            with self.subTest(sector=sector):
                make_disk(self.image, self.PARTS, sector=sector)
                before, _ = self.layout()
                code, text = self.run_it("--write")
                self.assertEqual(code, 0, text)
                after, usable = self.layout()  # Disk() checks both headers, their checksums and both tables
                self.assertEqual([part[:2] for part in after], [part[:2] for part in before])
                self.assertLess(usable - after[-1][2], MIB // sector, "it ends within 1 MiB of the last usable sector")

    def test_a_second_run_has_nothing_to_do(self):
        self.run_it("--write")
        before = self.image.read_bytes()
        code, text = self.run_it("--write")
        self.assertEqual((code, self.image.read_bytes() == before), (0, True), text)
        self.assertIn("nothing to do", text)

    def refused(self, message):
        before = self.image.read_bytes()
        code, text = self.run_it("--write")
        self.assertEqual((code, self.image.read_bytes() == before), (1, True), text)
        self.assertIn(message, text)

    def test_a_vm_that_is_not_stopped_is_refused(self):
        for self.state in ("running", "suspended", None):
            with self.subTest(state=self.state):
                self.refused("it must be stopped")

    def test_a_vm_that_tart_starts_meanwhile_is_refused(self):
        # tart holds this lock in its own process while the VM runs.
        holder = subprocess.Popen(
            [sys.executable, "-c", "import fcntl,sys; f=open(sys.argv[1],'r+b'); fcntl.lockf(f,fcntl.LOCK_EX); "
             "print('held',flush=True); sys.stdin.read()", str(self.image.parent / "config.json")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: holder.communicate())
        self.assertEqual(holder.stdout.readline(), "held\n")
        self.refused("tart uses the VM")

    def test_a_run_that_uses_the_shared_vms_is_respected(self):
        with open(self.home / ".tart" / "ntk-vm.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.refused("in use")

    def test_partitions_that_overlap_or_leave_the_disk_are_refused(self):
        for parts in ([(APFS, 1, 14), (mover.RECOVERY, 5, 2)], [(APFS, 0, 4), (mover.RECOVERY, 5, 2)]):
            with self.subTest(parts=parts):
                make_disk(self.image, parts)
                self.refused("overlap")

    def test_two_headers_with_one_table_are_refused(self):
        make_disk(self.image, self.PARTS, backup_table=2)
        self.refused("not where they should be")

    def test_another_last_partition_is_refused(self):
        make_disk(self.image, [(mover.RECOVERY, 1, 2), (APFS, 3, 4)])
        self.refused("not the recovery partition")

    def test_too_little_room_is_refused(self):
        make_disk(self.image, [(APFS, 1, 4), (mover.RECOVERY, 5, 6)])
        self.refused("smaller than the partition")

    def test_a_disk_that_grew_without_its_backup_table_is_refused(self):
        with open(self.image, "ab") as handle:
            handle.write(bytes(MIB))
        self.refused("not at the end of the disk")

    def test_a_damaged_table_is_refused(self):
        for offset, message in ((512 + 40, "checksum"), (2 * 512 + 32, "copies"), (512, "no GUID")):
            with self.subTest(offset=offset):
                make_disk(self.image, self.PARTS)
                data = bytearray(self.image.read_bytes())
                data[offset] ^= 1
                self.image.write_bytes(data)
                self.refused(message)

    def test_two_equal_tables_that_are_both_damaged_are_refused(self):
        data = bytearray(self.image.read_bytes())
        room = 128 * 128
        for table in (2 * 512, len(data) - 512 - room):
            data[table + 60] ^= 1  # the attributes of the first partition
        self.image.write_bytes(data)
        self.refused("copies")

    def test_a_copy_that_differs_leaves_the_table(self):
        before, _ = self.layout()
        real, calls = mover.Disk._sync, []

        def damaged_after_the_copy(disk):
            real(disk)
            calls.append(1)
            if len(calls) == 1:
                disk.file.seek(disk.plan()[1] * disk.sector + MIB + 5)
                disk.file.write(b"x")

        with mock.patch.object(mover.Disk, "_sync", damaged_after_the_copy):
            code, text = self.run_it("--write")
        self.assertEqual(code, 1, text)
        self.assertIn("the partition table was not changed", text)
        self.assertEqual(self.layout()[0], before)


if __name__ == "__main__":
    unittest.main()
