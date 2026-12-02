import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SLUG = "vercel-mcp-only"


class VercelMcpOnlyTest(unittest.TestCase):
    def test_separate_identity_has_only_official_oauth_endpoint(self):
        root = json.loads((ROOT / ".opulent-plugin/plugin.json").read_text())
        self.assertEqual(root["optionalPlugins"].count(f"./plugins/{SLUG}"), 1)
        self.assertEqual(root["optionalPlugins"].count("./plugins/vercel"), 1)
        manifest = json.loads((ROOT / f"plugins/{SLUG}/.opulent-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], SLUG)
        self.assertEqual(manifest["displayName"], "Vercel (MCP only)")
        self.assertEqual(manifest["mcpServers"], {SLUG: {"url": "https://mcp.vercel.com"}})
        self.assertFalse(set(manifest) & {"skills", "dependencies", "secrets", "connectionCheck", "optionalPlugins"})

    def test_bundle_root_digest_and_selected_bytes_fit_consumer_bounds(self):
        catalog = json.loads((ROOT / "catalog.json").read_text())
        listing = next(item for item in catalog["plugins"] if item["name"] == SLUG)
        full = next(item for item in catalog["plugins"] if item["name"] == "vercel")
        self.assertEqual(listing["path"], f"plugins/{SLUG}")
        self.assertEqual(listing["manifestPath"], ".opulent-plugin/plugin.json")
        self.assertEqual(listing["bundle"], f"catalog/bundles/{SLUG}.json")
        self.assertEqual(listing["dependencies"], [])
        self.assertEqual(listing["mcpServers"], [SLUG])
        self.assertFalse(set(listing["legacyIdentities"]) & set(full["legacyIdentities"]))
        bundle = json.loads((ROOT / listing["bundle"]).read_text())
        self.assertEqual(bundle["name"], SLUG)
        files = bundle["files"]
        self.assertEqual([file["path"] for file in files], [".opulent-plugin/plugin.json", "logo.svg"])
        self.assertEqual(listing["fileCount"], 2)
        self.assertEqual(len(bundle["entries"]), 2)
        total = 0
        triples = []
        for file, entry in zip(files, bundle["entries"]):
            data = file["content"].encode("utf-8")
            self.assertEqual(data, (ROOT / listing["path"] / file["path"]).read_bytes())
            self.assertEqual(file["mode"], "0644")
            self.assertEqual(entry, {"path": file["path"], "mode": "0644", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "text": True})
            total += len(data)
            triples.append([entry["path"], entry["mode"], entry["sha256"]])
        self.assertEqual(listing["bytes"], total)
        self.assertLessEqual(total, 655360)
        digest = "sha256:" + hashlib.sha256(json.dumps(triples, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(bundle["contentHash"], digest)
        self.assertEqual(listing["contentHash"], digest)


if __name__ == "__main__":
    unittest.main()
