# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Build the existing add-on without generated assets or external dependencies."""
import argparse
import hashlib
from pathlib import Path
import zipfile

# SHA-256 of https://www.gnu.org/licenses/gpl-3.0.txt with LF line endings.
GPL_V3_SHA256 = '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'dist/wall_kit.zip')
    args=parser.parse_args()
    package=Path(__file__).resolve().parents[1]/'addons/window_modular_kit'
    license_file=package/'COPYING'
    license_text=license_file.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(license_text).hexdigest()!=GPL_V3_SHA256:
        raise ValueError('Wall Kit COPYING must contain the complete, unmodified GNU GPL v3 text.')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output,'x',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(package.name+'/COPYING',license_text)
        for path in sorted(package.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix in ('.py','.json'):
                archive.write(path,Path(package.name)/path.relative_to(package))
    print(args.output.resolve())

if __name__=='__main__':
    main()
