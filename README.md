# Checking disk use after a GNU tar restore

A raw image can read back byte for byte and take up much more disk space after a backup round trip. This example creates an image with three 4 KiB data extents, archives it twice, and compares the files restored from the two compressed archives. Both use the same GNU tar `pax` format and gzip settings. The second archive adds `tar --sparse`.

Run on Linux with Python 3.8+, GNU tar, gzip, and a filesystem that supports sparse files.

```sh
python3 compare.py --size-mib 64
```

The columns show the apparent image size, the allocated size reported by `stat` in bytes, and the compressed archive size. The script checks the size and SHA-256 of both restored files. Allocation depends on the filesystem, mount options, and tar implementation. A filesystem with transparent compression or automatic hole creation can give different results. Set `TMPDIR` to choose the filesystem to test. Allow about four times the chosen image size in available space.

See the [GNU tar manual on sparse files](https://www.gnu.org/software/tar/manual/html_node/sparse.html).
