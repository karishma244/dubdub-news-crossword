import json
from http.client import HTTPConnection
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import demo

class QuietHandler(demo.Handler):
    def log_message(self,*args): pass

class LocalDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),QuietHandler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(timeout=2)
    def request(self,method,path,headers=None):
        conn=HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        conn.request(method,path,headers=headers or {}); response=conn.getresponse()
        status=response.status; body=response.read(); conn.close(); return status,body
    def test_data_uses_actual_shipped_puzzles(self):
        status,body=self.request('GET','/api/data')
        self.assertEqual(status,200); self.assertEqual(len(json.loads(body)['puzzles']),3)
    def test_only_allowlisted_files_are_served(self):
        status,_=self.request('GET','/.git/config'); self.assertEqual(status,404)
        status,_=self.request('GET','/../README.md'); self.assertEqual(status,404)
        status,_=self.request('GET','/live.js'); self.assertEqual(status,200)
        status,body=self.request('GET','/api/events?after=0'); self.assertEqual(status,200)
        self.assertIn('events',json.loads(body))
        status,_=self.request('GET','/api/events?after=invalid'); self.assertEqual(status,400)
    def test_cross_origin_and_unverified_jobs_rejected(self):
        status,_=self.request('POST','/api/test'); self.assertEqual(status,403)
        status,_=self.request('POST','/api/test',{'X-Demo-Token':demo.TOKEN,'Origin':'https://unrelated.example'})
        self.assertEqual(status,403)
        status,_=self.request('GET','/api/data',{'Host':'unrelated.example'})
        self.assertEqual(status,403)
    def test_valid_job_is_dispatched_without_arbitrary_commands(self):
        with patch('demo.launch_job',return_value=True) as run:
            status,_=self.request('POST','/api/test',{'X-Demo-Token':demo.TOKEN})
            self.assertEqual(status,202); run.assert_called_once_with('test')
        status,_=self.request('POST','/api/arbitrary',{'X-Demo-Token':demo.TOKEN})
        self.assertEqual(status,404)

if __name__=='__main__': unittest.main()
