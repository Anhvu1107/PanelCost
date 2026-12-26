"""Chạy từ thư mục dự án sau khi API ở cổng 8000 đã sẵn sàng."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from decimal import Decimal, InvalidOperation

spec = json.loads(Path(__file__).with_name('PC-001.json').read_text(encoding='utf-8'))
url = 'http://127.0.0.1:8000' + spec['endpoint']


def check_one(case):
    req = Request(url, data=json.dumps(case['request']).encode('utf-8'),
                  headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(req, timeout=8) as response:
            status, body = response.status, response.read()
    except HTTPError as error:
        status, body = error.code, error.read()
    wanted = case.get('expected_status', 200)
    if status != wanted:
        return f'HTTP {status}, mong đợi {wanted}. {body.decode("utf-8", "replace")[:160]}'
    if wanted != 200:
        return ''
    actual = json.loads(body)
    if not isinstance(actual, dict):
        return 'API cần trả một đối tượng JSON.'
    incorrect = []
    for key, value in case['expected'].items():
        got = actual.get(key)
        if isinstance(value, bool):
            equal = got is value
        else:
            try:
                equal = isinstance(got, str) and Decimal(got) == Decimal(value)
            except InvalidOperation:
                equal = False
        if not equal:
            incorrect.append(f'{key} nhận {got!r}, cần {value!r}')
    return ' | '.join(incorrect)


def main():
    good = 0
    for i, case in enumerate(spec['cases'], 1):
        try:
            errors = check_one(case)
        except (URLError, TimeoutError, ConnectionError) as e:
            raise SystemExit(f'Không kết nối được {url}. Hãy khởi động API trước. {e}') from e
        except (json.JSONDecodeError, UnicodeDecodeError):
            errors = 'Phản hồi không phải JSON hợp lệ.'
        if not errors:
            good += 1
        print(f'{i:02} {"FAIL" if errors else "PASS"}   {case["name"]} {errors}')
    print(f'{good}/{len(spec["cases"])} ca đạt.')
    return 0 if good == len(spec['cases']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
