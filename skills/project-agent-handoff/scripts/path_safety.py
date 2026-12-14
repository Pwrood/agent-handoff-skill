"""Classify lstat results without following links or rejecting cloud placeholders."""

import stat


def is_link(info):
    if stat.S_ISLNK(info.st_mode):
        return True
    if not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return False
    # Windows-only constants may be absent when testing synthetic tags on Unix.
    return getattr(info, "st_reparse_tag", 0) in (
        0, getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
        getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )
