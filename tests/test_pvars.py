import json
import tempfile
import unittest
from pathlib import Path

from pvars import format_json, format_text, main, parse_vars_value, scan_text


SAMPLE = '''---
vars: host, user, port, distro
---
Review SSH access for [[host]] as [[user]] on port [[port]].
'''


class ParseVarsValueTest(unittest.TestCase):
    def test_comma_list(self):
        self.assertEqual(parse_vars_value('host, user'), {'host', 'user'})

    def test_bracket_list(self):
        self.assertEqual(parse_vars_value('[host, port]'), {'host', 'port'})

    def test_empty(self):
        self.assertEqual(parse_vars_value(''), set())


class ScanTextTest(unittest.TestCase):
    def test_unused_and_undeclared(self):
        result = scan_text(Path('prompt.md'), SAMPLE)
        self.assertEqual(result.declared, {'host', 'user', 'port', 'distro'})
        self.assertEqual(result.used, {'host', 'user', 'port'})
        self.assertEqual(result.unused, {'distro'})
        self.assertEqual(result.undeclared, set())

    def test_no_frontmatter_does_not_flag_undeclared(self):
        result = scan_text(Path('prompt.md'), 'Hello [[name]]')
        self.assertEqual(result.used, {'name'})
        self.assertEqual(result.undeclared, set())

    def test_missing_declaration_is_reported(self):
        text = '''---
vars: host
---
Use [[host]] and [[port]].
'''
        result = scan_text(Path('prompt.md'), text)
        self.assertEqual(result.undeclared, {'port'})

    def test_spaces_inside_brackets(self):
        text = '''---
vars: host
---
Use [[ host ]].
'''
        result = scan_text(Path('prompt.md'), text)
        self.assertEqual(result.used, {'host'})


class FormattingTest(unittest.TestCase):
    def test_text_marks_unused(self):
        result = scan_text(Path('prompt.md'), SAMPLE)
        output = format_text([result], strict=True, quiet=False)
        self.assertIn('unused:   distro', output)
        self.assertIn('strict mode: findings present', output)

    def test_json_shape(self):
        result = scan_text(Path('prompt.md'), SAMPLE)
        payload = json.loads(format_json([result]))
        self.assertEqual(payload[0]['unused'], ['distro'])
        self.assertEqual(payload[0]['path'], 'prompt.md')


class MainTest(unittest.TestCase):
    def test_strict_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            path.write_text(SAMPLE, encoding='utf-8')
            self.assertEqual(main([str(path), '--strict', '--quiet']), 1)

    def test_clean_file_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            text = '''---
vars: host
---
Use [[host]].
'''
            path.write_text(text, encoding='utf-8')
            self.assertEqual(main([str(path), '--strict', '--quiet']), 0)

    def test_json_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            path.write_text(SAMPLE, encoding='utf-8')
            self.assertEqual(main([str(path), '--json']), 0)


if __name__ == '__main__':
    unittest.main()
