"""Prototype assembly checks; no browser or network needed."""
import json
from pathlib import Path
import unittest
from build_prototype import assemble
ROOT = Path(__file__).resolve().parent

class PrototypeTests(unittest.TestCase):
    def test_json_is_script_safe_and_recoverable(self):
        data = {'label': '</script><script>alert(1)</script>'}
        result = assemble('{{ENGINE}}\nconst D={{DATA}}', 'const x=1;', data)
        self.assertNotIn('</script>', result)
        self.assertEqual(json.loads(result.split('const D=')[1]), data)

    def test_bad_templates_and_nonfinite_data_fail(self):
        for template in ('{{ENGINE}}', '{{ENGINE}}{{DATA}}{{DATA}}'):
            with self.assertRaises(ValueError):
                assemble(template, '', {})
        with self.assertRaises(ValueError):
            assemble('{{ENGINE}}{{DATA}}', '', {'x': float('nan')})

    def test_outputs_and_engine_match(self):
        html = (ROOT/'BART_Team6.html').read_text()
        self.assertEqual(html, (ROOT/'docs/index.html').read_text())
        script = html.split('<script>\n', 1)[1]
        engine, payload = script.split('const D={', 1)
        self.assertEqual(engine.strip(), (ROOT/'decision/engine.js').read_text().strip())
        data, _ = json.JSONDecoder().raw_decode('{'+payload)
        self.assertEqual(len(data['test']), 360)
        self.assertEqual(sum(None not in d['v'][0] for d in data['test']), 359)

if __name__ == '__main__':
    unittest.main()
