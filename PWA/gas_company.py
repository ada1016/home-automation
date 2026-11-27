"""Independent Shin Shin Gas transaction, based on tab5's gas_meter.py."""
import requests
from bs4 import BeautifulSoup

LOGIN_URL = 'https://www.shinshingas.com.tw/Customer_Service/gas_degree/consumer_diyUserNo'
SUBMIT_URL = 'https://www.shinshingas.com.tw/Customer_Service/gas_degree/consumer_diy_result'
PREFIX = 'ctl00$ContentPlaceHolder1$'


def validate_reading(value):
    if not isinstance(value, str) or not value.strip() or not value.strip().isascii() or not value.strip().isdigit() or len(value.strip()) > 4:
        raise ValueError('Enter one to four digits.')
    return value.strip().zfill(4)


def hidden_fields(soup):
    result = {}
    for key in ('__VIEWSTATE', '__EVENTVALIDATION', '__VIEWSTATEGENERATOR'):
        field = soup.find('input', attrs={'name': key}) or soup.find('input', id=key)
        if field is not None:
            result[key] = field.get('value', '')
    if '__VIEWSTATE' not in result:
        raise RuntimeError('Gas company page missing __VIEWSTATE')
    return result


def parse_result(soup, reading):
    confirmation = '自報度數成功' in soup.get_text(' ', strip=True)
    table = soup.find('table', id='ContentPlaceHolder1_DataGrid1')
    contains = table is not None and reading in table.get_text(' ', strip=True)
    company_date = company_reading = ''
    if table:
        for row in table.find_all('tr'):
            cells = [cell.get_text(' ', strip=True) for cell in row.find_all(['td', 'th'])]
            if reading in cells:
                index = cells.index(reading)
                company_reading = reading
                company_date = cells[index - 1] if index else next((v for v in cells if v and v != reading), '')
                break
    return {'success': confirmation or contains, 'confirmation': confirmation,
            'history_found': table is not None, 'history_contains_reading': contains,
            'company_date': company_date, 'company_reading': company_reading}


class SubmissionUncertain(Exception):
    """The final POST may have reached the company; do not retry blindly."""


def account_data(soup):
    """Extract only the visible account and history fields from a company page."""
    ids = {'account': 'AccountNO', 'name': 'AccountName', 'privacy': 'lblShow',
           'phone': 'HomeTEL', 'address': 'Address'}
    details = {}
    for key, suffix in ids.items():
        element = soup.find(id='ContentPlaceHolder1_' + suffix)
        details[key] = element.get_text(' ', strip=True) if element else ''
    table = soup.find('table', id='ContentPlaceHolder1_DataGrid1')
    history = []
    if table:
        rows = table.find_all('tr')
        for row in rows[1:]:
            cells = [cell.get_text(' ', strip=True) for cell in row.find_all(['td', 'th'], recursive=False)]
            if len(cells) >= 2:
                history.append({'date': cells[0], 'reading': cells[1]})
    message = soup.find(id='ContentPlaceHolder1_Mssage')
    return {'details': details, 'history': history,
            'message': message.get_text(' ', strip=True) if message else ''}


def login(session, user_id, phone_zone, phone_number):
    session.headers.update({'User-Agent': 'Mozilla/5.0 (Home Gas Meter)',
                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'})
    response = session.get(LOGIN_URL, timeout=20)
    response.raise_for_status()
    fields = hidden_fields(BeautifulSoup(response.content, 'html.parser'))
    fields.update({PREFIX + 'AccountNO': user_id, PREFIX + 'txtZone': phone_zone,
                   PREFIX + 'txtTel': phone_number, PREFIX + 'Button1': '確認送出'})
    response = session.post(LOGIN_URL, data=fields, allow_redirects=True, timeout=20)
    response.raise_for_status()
    meter = BeautifulSoup(response.content, 'html.parser')
    if any(meter.find(attrs={'name': PREFIX + 'no' + str(i)}) is None for i in range(1, 5)):
        raise RuntimeError('Login failed: meter-entry fields were not found')
    return meter


def load_account(user_id, phone_zone, phone_number):
    with requests.Session() as session:
        return account_data(login(session, user_id, phone_zone, phone_number))


def submit(reading, user_id, phone_zone, phone_number):
    reading = validate_reading(reading)
    with requests.Session() as session:
        meter = login(session, user_id, phone_zone, phone_number)
        payload = hidden_fields(meter)
        payload.update({PREFIX + 'no' + str(i): digit for i, digit in enumerate(reading, 1)})
        field = meter.find('input', id='ContentPlaceHolder1_hidData')
        payload[PREFIX + 'hidData'] = field.get('value', '1') if field else '1'
        payload[PREFIX + 'LinkButton1'] = '確認送出'
        try:
            response = session.post(SUBMIT_URL, data=payload, allow_redirects=True, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            result = parse_result(soup, reading)
            result.update(account_data(soup))
            return result
        except Exception as exc:
            raise SubmissionUncertain('The company response could not be verified.') from exc
