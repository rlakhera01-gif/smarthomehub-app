"""Check all customer filters, the report pages and the demo schema offline."""
import http.client
import re
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.parse import urlencode, unquote_plus

import webapp


class AppChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / 'demo.db'
        webapp.db.initialize(cls.path)
        cls.server = webapp.AppServer(('127.0.0.1', 0), cls.path)
        cls.addClassCleanup(cls.server.server_close)
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join, 5)
        cls.addClassCleanup(cls.server.shutdown)

    def page(self, query):
        with closing(http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=8)) as conn:
            conn.request('GET', '/?page=' + query)
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            return response.read().decode()

    def save(self, **fields):
        body = urlencode(dict(csrf=self.server.token, **fields))
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        with closing(http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=8)) as conn:
            conn.request('POST', '/save', body, headers)
            response = conn.getresponse()
            response.read()
            self.assertEqual(response.status, 303)
            return unquote_plus(response.getheader('Location'))

    def test_last_hub_deletion_rolls_back(self):
        # Hub 12 is the only hub for customer 8. Cascades must roll back too.
        with closing(webapp.db.connect(self.path)) as db:
            before = list(db.execute('SELECT HID, CID FROM HUB ORDER BY HID'))
            result = self.save(op='delete', table='HUB', id=12, confirmed='yes')
            self.assertIn('error=1', result)
            self.assertEqual(list(db.execute('SELECT HID, CID FROM HUB ORDER BY HID')), before)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM DEVICE').fetchone()[0], 24)
            self.assertEqual(webapp.db.validate_database(db), [])

    def test_plan_lifecycle(self):
        with closing(webapp.db.connect(self.path)) as db:
            name = 'Test plan'
            created = self.save(op='create', table='PLAN', PName=name, Cost='12.00')
            self.assertIn('Saved.', created)
            pid, = db.execute('SELECT PID FROM PLAN WHERE PName=?', (name,)).fetchone()
            updated = self.save(op='update', table='PLAN', id=pid, PName=name, Cost='18.00')
            self.assertIn('Saved.', updated)
            self.assertEqual(db.execute('SELECT Cost FROM PLAN WHERE PID=?', (pid,)).fetchone()[0], 18)
            deleted = self.save(op='delete', table='PLAN', id=pid, confirmed='yes')
            self.assertIn('Saved.', deleted)
            self.assertIsNone(db.execute('SELECT PID FROM PLAN WHERE PID=?', (pid,)).fetchone())

    def test_relations(self):
        with closing(webapp.db.connect(self.path)) as db:
            self.assertEqual(webapp.db.validate_database(db), [])
            tables = {r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            self.assertEqual(len(tables), 14)
            self.assertEqual(tables, set(webapp.db.TABLES))

    def test_filter_matches_join(self):
        with closing(webapp.db.connect(self.path)) as db:
            customers = [r[0] for r in db.execute('SELECT CID FROM CUSTOMER')]
            self.assertEqual(len(customers), 8)
            for cid in customers:
                expected = sorted(r[0] for r in db.execute(
                    'SELECT r.RID FROM RULE r JOIN HUB h ON r.HID=h.HID WHERE h.CID=?', (cid,)))
                for param in ('CID', 'cid'):
                    with self.subTest(customer=cid, parameter=param):
                        html = self.page(f'rules&{param}={cid}')
                        actual = sorted(map(int, re.findall(r'/links\?rid=(\d+)', html)))
                        self.assertEqual(expected, actual)

    def test_report_pages(self):
        for number, value in enumerate(['2026-09','2.5','Device 08','59.98','Sam Lee','39.98','28.74'], 1):
            with self.subTest(report=number):
                self.assertIn(value, self.page(f'reports&report={number}'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
