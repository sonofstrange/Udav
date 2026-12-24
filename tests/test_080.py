import os,sys,subprocess,tempfile,unittest
from pathlib import Path
from udav import to_python
class NewTest(unittest.TestCase):
 def test_types(self):
  scope={}
  exec(to_python('вои = дружина([1, 2])\nсчёт = летопись(a=1)\nвесть = словеса(42)\nзнак = письмена(65)\nстарое = список([3])'),scope)
  self.assertEqual((scope['вои'],scope['счёт'],scope['весть'],scope['знак'],scope['старое']),([1,2],{'a':1},'42','A',[3]))
 def test_main_and_import(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'kniga.py'
   path.write_text('# coding: udav\nцарь батюшка главный:\n    молвить("Слава")\n',encoding='utf-8')
   for args,expected in [([str(path)],'Слава\n'),(['-c','import kniga'],'')]:
    p=subprocess.run([sys.executable,*args],cwd=tmp,capture_output=True,text=True)
    self.assertEqual((p.returncode,p.stdout),(0,expected),p.stderr)
 def test_while_and_preservation(self):
  s='x=0\nдоколе мир стоит:\n    x+=1\n    отступить\nстр = "царь батюшка главный:"\n# доколе мир стоит:\n'
  scope={};exec(to_python(s),scope)
  self.assertEqual(scope['x'],1);self.assertEqual(scope['стр'],'царь батюшка главный:')
 def test_wrong_phrase_and_comments(self):
  for s in ('царь = 1\n','царь батюшка другой:\n','царь # батюшка главный:\n'):
   self.assertEqual(to_python(s),s)
