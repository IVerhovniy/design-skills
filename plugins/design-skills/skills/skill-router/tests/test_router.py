"""The routing table that the session-start hook puts into the conversation. Run: python3 test_router.py"""
import json, os, re, subprocess, unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3]
HOOK_OUTPUT_LIMIT = 10_000  # Claude Code cuts longer hook output out of the conversation


def session_start():
    hook, = json.loads((PLUGIN / 'hooks/hooks.json').read_text())['hooks']['SessionStart']
    command = hook['hooks'][0]['command']
    return hook['matcher'], subprocess.run(
        ['sh', '-c', command], env={**os.environ, 'CLAUDE_PLUGIN_ROOT': str(PLUGIN)},
        capture_output=True, text=True, check=True).stdout


class Router(unittest.TestCase):
    def test_every_skill_is_in_the_table(self):
        table = '\n'.join(l for l in session_start()[1].splitlines() if l.startswith('|'))
        skills = {p.parent.name for p in (PLUGIN / 'skills').glob('*/SKILL.md')} - {'skill-router'}
        self.assertEqual({s for s in skills if not re.search(rf'(?<![\w-]){s}(?![\w-])', table)}, set())

    def test_hook_shows_the_rules_without_the_skill_header(self):
        text = session_start()[1]
        self.assertIn('# Skill router', text)
        self.assertNotIn('description:', text)
        self.assertLess(len(text), HOOK_OUTPUT_LIMIT)

    def test_hook_runs_when_the_conversation_has_no_table_yet(self):
        self.assertEqual(set(session_start()[0].split('|')), {'startup', 'clear', 'compact'})

    def test_files_named_in_the_rules_exist(self):
        folder = PLUGIN / 'skills/skill-router'
        for name in re.findall(r'`(references/[\w.-]+)`', session_start()[1]):
            self.assertTrue((folder / name).is_file(), name)


if __name__ == '__main__':
    unittest.main()
