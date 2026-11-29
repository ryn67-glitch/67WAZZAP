
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDTHS = (375, 960, 1200, 1920, 2560)
PAGES = ('', 'schedule')
CHROME_CANDIDATES = (
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
)


def find_chrome():
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    found = shutil.which('chrome') or shutil.which('msedge')
    if found:
        return found
    raise SystemExit('Не найден Chrome/Edge — укажите путь через --chrome')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8000', help='Адрес запущенного сервера')
    parser.add_argument('--out', default=str(ROOT / 'screenshots'), help='Папка для PNG')
    parser.add_argument('--chrome', help='Путь к chrome.exe / msedge.exe')
    args = parser.parse_args()

    chrome = args.chrome or find_chrome()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip('/')

    for width in WIDTHS:
        for page in PAGES:
            name = page or 'home'
            target = f'{base}/{page}/' if page else f'{base}/'
            filename = out_dir / f'{name}-{width}.png'
            subprocess.run(
                [
                    chrome, '--headless=new', '--disable-gpu', '--no-first-run',
                    '--hide-scrollbars', '--force-device-scale-factor=1',
                    f'--window-size={width},1200', f'--screenshot={filename}', target,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f'{filename.name}: {filename.stat().st_size} bytes')


if __name__ == '__main__':
    main()
