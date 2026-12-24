import os,subprocess,sys,tempfile,unittest
from pathlib import Path
from udav import to_python
from udav.lexicon import ALL_UDAV_TO_PYTHON

class AiAliasesTests(unittest.TestCase):
 def test_translation(self):
  aliases={'ведун':'openai','Ведун':'OpenAI','ключ_ведуна':'api_key',
           'ответы_ведуна':'responses','воззвать':'create','лик_разума':'model',
           'вопрос':'input','текст_ответа':'output_text'}
  for alias,target in aliases.items():
   self.assertEqual(ALL_UDAV_TO_PYTHON[alias],target)
   self.assertEqual(to_python(alias),target)
 def test_legacy_and_strings(self):
  s='"ведун вопрос воззвать" # ведун\n'
  self.assertEqual(to_python(s),s)
  self.assertEqual(to_python('внемлить("вопрос")'),'input("вопрос")')
  self.assertEqual(to_python('у_респонсес.у_сотворить(у_модел="x")'),'responses.create(model="x")')
 def test_sdk_shape_offline(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   (root/'openai.py').write_text('''class OpenAI:
    def __init__(self, api_key):
        assert api_key == "ключ"
        self.responses = self
    def create(self, model, input):
        assert model == "модель" and input == "вопрос"
        self.output_text = "ответ"
        return self
''',encoding='utf-8')
   (root/'main.py').write_text('''# coding: udav
от ведун внедрить Ведун
царь батюшка главный:
    советник = Ведун(ключ_ведуна="ключ")
    ответ = советник.ответы_ведуна.воззвать(лик_разума="модель", вопрос="вопрос")
    молвить(ответ.текст_ответа)
''',encoding='utf-8')
   r=subprocess.run([sys.executable,str(root/'main.py')],cwd=tmp,capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stderr)
   self.assertEqual(r.stdout,'ответ\n')
