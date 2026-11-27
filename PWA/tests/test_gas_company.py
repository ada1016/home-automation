import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup
import gas_company as gas

class Response:
    def __init__(self, content): self.content = ('<meta charset="utf-8">' + content).encode()
    def raise_for_status(self): pass

class Session:
    def __init__(self): self.headers = {}; self.calls = []
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def get(self, url, **kwargs):
        self.calls.append(('get', url, kwargs)); return Response('<input name="__VIEWSTATE" value="login">')
    def post(self, url, **kwargs):
        self.calls.append(('post', url, kwargs))
        if url == gas.LOGIN_URL:
            return Response('<input name="__VIEWSTATE" value="meter">' + ''.join('<input name="%sno%d">' % (gas.PREFIX, i) for i in range(1, 5)) + '<input id="ContentPlaceHolder1_hidData" value="abc">')
        return Response('<p>自報度數成功</p>')

class GasTests(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(gas.validate_reading(' 12 '), '0012')
        for value in ('', '12345', '12.3', '１２', None, 123):
            with self.subTest(value=value), self.assertRaises(ValueError): gas.validate_reading(value)

    def test_transaction_payload_and_confirmation(self):
        session = Session()
        with patch.object(gas.requests, 'Session', return_value=session):
            result = gas.submit('12', 'account', '02', '12345678')
        self.assertTrue(result['success'])
        login = session.calls[1][2]['data']
        self.assertEqual(login[gas.PREFIX + 'AccountNO'], 'account')
        payload = session.calls[2][2]['data']
        self.assertEqual(''.join(payload[gas.PREFIX + 'no' + str(i)] for i in range(1, 5)), '0012')
        self.assertEqual(payload[gas.PREFIX + 'hidData'], 'abc')
        self.assertEqual(payload['__VIEWSTATE'], 'meter')

    def test_history_and_unconfirmed(self):
        soup = BeautifulSoup('<table id="ContentPlaceHolder1_DataGrid1"><tr><td>2026-01-02</td><td>0012</td></tr></table>', 'html.parser')
        result = gas.parse_result(soup, '0012')
        self.assertTrue(result['success'])
        self.assertEqual(result['company_date'], '2026-01-02')
        self.assertFalse(gas.parse_result(BeautifulSoup('<p>error</p>', 'html.parser'), '0012')['success'])

    def test_company_account_and_history_fields(self):
        html = """<span id="ContentPlaceHolder1_AccountNO">1234567</span>
        <span id="ContentPlaceHolder1_AccountName">王O明</span>
        <span id="ContentPlaceHolder1_lblShow">部份姓名不顯示</span>
        <span id="ContentPlaceHolder1_HomeTEL">02-12345678</span>
        <span id="ContentPlaceHolder1_Address">範例地址</span>
        <table id="ContentPlaceHolder1_DataGrid1"><tr><td>自報日期</td><td>度數</td></tr>
        <tr><td>2026-11-27 20:00:12</td><td>1526</td></tr></table>
        <span id="ContentPlaceHolder1_Mssage">自報度數成功</span>"""
        data = gas.account_data(BeautifulSoup(html, 'html.parser'))
        self.assertEqual(data['details']['name'], '王O明')
        self.assertEqual(data['history'], [{'date': '2026-11-27 20:00:12', 'reading': '1526'}])
        self.assertEqual(data['message'], '自報度數成功')

    def test_final_post_failure_is_uncertain(self):
        session = Session()
        original = session.post
        def post(url, **kwargs):
            if url == gas.SUBMIT_URL: raise gas.requests.Timeout()
            return original(url, **kwargs)
        session.post = post
        with patch.object(gas.requests, 'Session', return_value=session), self.assertRaises(gas.SubmissionUncertain):
            gas.submit('12', 'account', '02', '12345678')

if __name__ == '__main__': unittest.main()
