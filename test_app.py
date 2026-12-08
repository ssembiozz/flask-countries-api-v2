import unittest
import tempfile
import os
import hashlib
import sqlite3
from main import app, VERIFY_TOKEN, normalize_text

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DB_PATH=os.path.join(self.tmp.name,'test.sqlite3'))
        self.client = app.test_client()
    def tearDown(self):
        self.tmp.cleanup()
    def test_crud(self):
        c = self.client
        url = '/api/countries/'
        self.assertEqual(len(c.get(url).json),4)
        data = dict(name='Germany',capital='Berlin',language='German',population=83000000,area=357000,continent='Europe',gdp=4500)
        r = c.post(url,json=data)
        self.assertEqual(r.status_code,201)
        item = url+r.json['id']
        self.assertEqual(c.get(item).json['name'],'Germany')
        data['population']=84000000
        self.assertEqual(c.put(item,json=data).json['population'],84000000)
        self.assertEqual(c.delete(item).status_code,400)
        self.assertEqual(c.get(item).status_code,200)
        self.assertEqual(c.delete(item+'?confirm=true').status_code,204)
        self.assertEqual(c.get(item).status_code,404)
        self.assertEqual(c.get(url+'statistics/population').json['count'],4)
        self.assertEqual(len(c.get(url).json),4)
        with sqlite3.connect(app.config['DB_PATH']) as conn:
            self.assertEqual(conn.execute('SELECT deleted FROM countries WHERE id=?',(r.json['id'],)).fetchone()[0],1)
        rows=c.get(url+'?sort_by=population&order=desc').json
        self.assertEqual(rows[0]['name'],'Китай')
    def test_verification(self):
        url='/api/disease/'
        r=self.client.post(url,json=dict(country='Verification',disease=VERIFY_TOKEN,date='2026-11-08',sick=0,recovered=0,deaths=0))
        self.assertEqual(r.status_code,201)
        for path in (url,url+r.json['id']):
            result=self.client.get(path)
            self.assertEqual(result.status_code,200)
            self.assertIn(VERIFY_TOKEN,result.get_data(as_text=True))
            self.assertEqual(result.headers['X-Verify-Hash'],hashlib.sha256(normalize_text(result.get_data(as_text=True)).encode()).hexdigest())
    def test_swagger(self):
        self.assertEqual(self.client.get('/swagger/').status_code,200)
        self.assertEqual(self.client.get('/swagger.json').status_code,200)
