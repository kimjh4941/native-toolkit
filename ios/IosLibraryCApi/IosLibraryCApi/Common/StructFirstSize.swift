//
//  StructFirstSize.swift
//  IosLibraryCApi
//

/// The `sizeof` of an input struct that starts with `struct_size` in the first release that had it: the
/// smallest `struct_size` that `StructReader` accepts.
///
/// `known` is the number of each struct of the headers. It has no default, so that a new struct does not
/// compile without a line in `StructFirstSizeTable.swift`. When a struct gains a field its number stays: a
/// caller built with the older header passes the older size.
struct StructFirstSize<T> {
    let bytes: Int
}
