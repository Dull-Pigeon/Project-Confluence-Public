"""Build the existing add-on without generated assets or external dependencies."""
import argparse
from pathlib import Path
import zipfile

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'dist/window_modular_kit.zip')
    args=parser.parse_args()
    package=Path(__file__).resolve().parents[1]/'addons/window_modular_kit'
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output,'x',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix in ('.py','.json'):
                archive.write(path,Path(package.name)/path.relative_to(package))
    print(args.output.resolve())

if __name__=='__main__':
    main()
