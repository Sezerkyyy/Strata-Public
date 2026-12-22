"""Regression cases for the offline specification and bundled reference only."""
import json
import tempfile
import unittest
import sys
import zipfile
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import check_strategy as spec

V1 = ROOT/"spec"/"v1"
def fixture(name):
    return spec.decode((V1/"fixtures"/(name+".json")).read_bytes())

class Specification(unittest.TestCase):
    def setUp(self):
        self.m=spec.package(V1/"example")
        self.c=fixture("context")

    def test_reference(self):
        spec.context(self.m,self.c)
        spec.decision(self.c,fixture("decision"))
        spec.context(self.m,fixture("long"))
        self.assertEqual(spec.decode((V1/"example"/"strata.json").read_bytes()),self.m)

    def test_actions(self):
        for action in ("open_long","open_short"):
            spec.decision(self.c,dict(action=action,reason="test",fraction=.25))
        for side in ("long","short"):
            c=fixture("long")
            c["position"]["side"]=side
            spec.context(self.m,c)
            spec.decision(c,dict(action="close",reason="exit"))
            with self.assertRaises(ValueError):
                spec.decision(c,dict(action="open_short",fraction=.1,reason="add"))

    def test_bad_decisions(self):
        for f in (0,-1,1.1,True,float("nan"),"0.1"):
            with self.assertRaises(ValueError):
                spec.decision(self.c,dict(action="open_long",reason="entry",fraction=f))
        for d in ({"action":"close","reason":"exit"},{"action":"hold","reason":"ok","url":"x"},
                  {"action":"buy","reason":"test"},{"action":"hold","reason":""}):
            with self.assertRaises(ValueError):
                spec.decision(self.c,d)

    def test_input(self):
        for key,value in (("side","unknown"),("avg_price","0"),("held_bars",True)):
            c=deepcopy(self.c)
            c["position"][key]=value
            with self.assertRaises(ValueError):
                spec.context(self.m,c)
        for key,value in (("close_ms",0),("open_ms",1),("close","0"),("volume","-2")):
            c=deepcopy(self.c)
            c["bars"][1][key]=value
            with self.assertRaises(ValueError):
                spec.context(self.m,c)

    def test_manifest(self):
        for patch in ({"api":"nexus"},{"entry":"main.py"},{"contract":"strata.strategy/2"},
                      {"params":{"window":False}},{"params":{"window":3}},{"symbol":"BTC-USDT-SWAP"}):
            with self.assertRaises(ValueError):
                spec.manifest(self.m|patch)
        with self.assertRaises(ValueError):
            spec.decode(b'{"x":1,"x":2}')

    def test_zip_without_import(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tools") as directory:
            path=Path(directory)/"demo.zip"
            with zipfile.ZipFile(path,"w") as z:
                z.writestr("strata.json",json.dumps(self.m))
                z.writestr("strategy.py","raise RuntimeError('never execute')\ndef on_bar(context): pass")
            self.assertEqual(spec.package(path),self.m)
            with zipfile.ZipFile(path,"a") as z:
                z.writestr("logic/direct.py","import aiohttp")
            with self.assertRaises(ValueError):
                spec.package(path)

if __name__=="__main__":
    unittest.main(verbosity=2)
