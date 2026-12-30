"""Offline tests with explicitly synthetic GitHub API responses."""
import importlib.util
import unittest
from unittest.mock import patch
from pathlib import Path
import xml.etree.ElementTree as ET

spec=importlib.util.spec_from_file_location("generator",Path(__file__).parents[1]/"scripts/update_profile.py")
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

def repository(name, fork=False):
    return {"name":name,"full_name":"tester/"+name,"owner":{"login":"tester"},"private":False,
            "fork":fork,"html_url":"https://github.com/tester/"+name,"description":"A | <b>test</b>",
            "language":"Python","stargazers_count":3,"forks_count":1,"pushed_at":"2026-12-01T00:00:00Z","archived":False}

def pull(number, state, merged_at):
    return {"number":number,"title":"A | fix [issue]","repository_url":"https://api.github.com/repos/upstream/project",
            "pull_request":{"merged_at":merged_at},"state":state,"html_url":f"https://github.com/upstream/project/pull/{number}",
            "updated_at":"2026-12-01T00:00:00Z"}

def mock_request(token,path,params=None,body=None):
    if path=="/users/tester/repos":
        return [repository("tester"),repository("code"),repository("fork",True)]
    if path=="/repos/tester/code/languages":return {"Python":75,"Go":25}
    if path=="/search/issues":
        q=params["q"]
        assert "is:public" in q and "-user:tester" in q
        n=1 if "is:merged" in q or "is:open" in q else 2 if "is:closed" in q else 3
        return {"total_count":n,"incomplete_results":False,"items":[pull(1,"open",None),pull(2,"closed","2026-12-01"),pull(3,"closed",None)]}
    if path=="/graphql":
        return {"data":{"user":{"contributionsCollection":{"startedAt":"2025-12-01","endedAt":"2026-12-01","totalCommitContributions":3,
          "totalPullRequestContributions":3,"totalIssueContributions":1,"totalPullRequestReviewContributions":2,
          "contributionCalendar":{"totalContributions":9,"weeks":[{"contributionDays":[{"date":"2026-11-30","contributionCount":9,"weekday":1}]}]}}}}}
    raise AssertionError(path)

class Tests(unittest.TestCase):
    @patch.object(g,"request",side_effect=mock_request)
    def test_public_snapshot(self, req):
        d=g.fetch("TEST_ONLY","tester")
        self.assertEqual(d["stats"]["repositories"],3)
        self.assertEqual(d["stats"]["original_repositories"],1)
        self.assertEqual(d["stats"]["stars"],3)
        self.assertEqual(d["stats"]["external_merged"],1)
        self.assertEqual(d["stats"]["external_closed"],1)
        self.assertEqual([p["status"] for p in d["prs"]],["open","merged","closed"])
        self.assertEqual([l["percentage"] for l in d["languages"]],[75.0,25.0])
        self.assertEqual([r["name"] for r in d["repos"]],["code"])
        ET.fromstring(g.dashboard(d))
        block=g.render_block(d)
        self.assertIn("upstream/project",block)
        self.assertIn("<summary><code>visitor@tester:~$ prs merged</code></summary>",block)
        self.assertIn("<details open>",block)
        self.assertEqual(block.count("<details"),block.count("</details>"))
        self.assertNotIn("github.io",block)
        self.assertNotIn("<script",block)
        self.assertIn(r"A \| fix \[issue\]",g.render_block(d))
    def test_pending_state(self):
        d={"ready":False,"calendar":[],"languages":[],"stats":{}}
        ET.fromstring(g.dashboard(d))
        self.assertIn("first successful",g.render_block(d))
        self.assertNotIn("0 PUBLIC REPOS",g.dashboard(d))
    def test_manual_content_preserved(self):
        readme="manual pre\n"+g.START+"\nold\n"+g.END+"\nmanual post"
        self.assertEqual(g.replace_block(readme,"new"),"manual pre\n"+g.START+"\nnew\n"+g.END+"\nmanual post")
        with self.assertRaises(ValueError):g.replace_block("no markers","x")
    def test_bad_url(self):
        with self.assertRaises(ValueError):g.github_link("javascript:alert(1)")
    @patch.object(g,"request",side_effect=RuntimeError("network failed"))
    def test_failure(self,req):
        with self.assertRaises(RuntimeError):g.fetch("TEST_ONLY","tester")

if __name__=="__main__":unittest.main()
