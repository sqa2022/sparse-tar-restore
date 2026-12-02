"""Measure what GNU tar restores from ordinary and sparse compressed archives."""

import argparse
import gzip
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def create_image(path, size):
    with path.open('wb') as stream:
        stream.truncate(size)
        for index, offset in enumerate((0, size // 2, size - 4096)):
            stream.seek(offset)
            stream.write(hashlib.shake_256(bytes([index])).digest(4096))
        stream.flush()
        os.fsync(stream.fileno())


def compare(root, size):
    source = root / 'lab.img'
    create_image(source, size)
    expected_hash = sha256(source)
    source_allocated = source.stat().st_blocks * 512
    if source_allocated >= size:
        raise RuntimeError('The test directory did not produce a sparse file.')
    print(f'SHA-256 {expected_hash}')
    print('method\tlogical_bytes\tallocated_bytes\tgzip_bytes')
    print(f'source\t{source.stat().st_size}\t{source_allocated}\t-')
    allocation = {}
    for label, options in [('ordinary', []), ('sparse', ['--sparse'])]:
        archive = root / f'{label}.tar'
        subprocess.run(['tar', '--format=pax', *options, '-cf', str(archive),
                        '-C', str(root), source.name], check=True)
        packed = root / f'{label}.tar.gz'
        with archive.open('rb') as src, packed.open('wb') as dst:
            with gzip.GzipFile(filename='', mode='wb', fileobj=dst, mtime=0) as gz:
                shutil.copyfileobj(src, gz)
        destination = root / label
        destination.mkdir()
        subprocess.run(['tar', '-xzf', str(packed), '-C', str(destination)], check=True)
        restored = destination / source.name
        stat = restored.stat()
        if stat.st_size != size or sha256(restored) != expected_hash:
            raise RuntimeError(f'{label} failed the size or content check')
        allocation[label] = stat.st_blocks * 512
        print(f'{label}\t{stat.st_size}\t{allocation[label]}\t{packed.stat().st_size}')
    if allocation['sparse'] >= allocation['ordinary']:
        raise RuntimeError('This filesystem did not show a difference in allocation.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size-mib', choices=[16, 64, 128], type=int, default=64)
    args = parser.parse_args()
    version = subprocess.check_output(['tar', '--version'], text=True).splitlines()[0]
    if 'GNU tar' not in version or not hasattr(os.stat_result, 'st_blocks'):
        parser.exit(2, 'Run on a Unix filesystem with block accounting and GNU tar.\n')
    print(version)
    with tempfile.TemporaryDirectory(prefix='tar-allocation-') as directory:
        compare(Path(directory), args.size_mib * 1024 * 1024)


if __name__ == '__main__':
    main()
