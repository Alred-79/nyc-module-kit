"""Offline checks for the phone distribution's authenticated API and Expo routes."""
import json
import subprocess
import unittest
from pathlib import Path

import yaml


template = yaml.load(Path(__file__).with_name("scout.yml").read_text(), Loader=yaml.BaseLoader)
resources = template["Resources"]


class PhoneTests(unittest.TestCase):
    def test_authenticated_api_bypasses_cache_and_web_rewrite(self):
        config = resources["PhoneDistribution"]["Properties"]["DistributionConfig"]
        rules = {b["PathPattern"]: b for b in config["CacheBehaviors"]}
        for r in [rules["/v1/*"], rules["/health"]]:
            self.assertEqual(r["TargetOriginId"], "api")
            self.assertEqual(r["ViewerProtocolPolicy"], "https-only")
            self.assertEqual(r["CachePolicyId"], "4135ea2d-6df8-44a3-9df3-4b5a84be39ad")
            self.assertNotIn("FunctionAssociations", r)
        self.assertEqual(rules["/v1/*"]["OriginRequestPolicyId"], "b689b0a8-53d0-40ab-baf2-68738e2966ac")
        self.assertIn("PATCH", rules["/v1/*"]["AllowedMethods"])
        self.assertEqual(config["DefaultCacheBehavior"]["TargetOriginId"], "web")

    def test_private_origins(self):
        config = resources["PhoneDistribution"]["Properties"]["DistributionConfig"]
        origins = {o["Id"]: o for o in config["Origins"]}
        self.assertEqual(origins["api"]["VpcOriginConfig"]["VpcOriginId"], "PhoneApiOrigin.Id")
        self.assertEqual(origins["web"]["OriginAccessControlId"], "PhoneAssetAccess.Id")
        statement, = resources["PhoneAssetPolicy"]["Properties"]["PolicyDocument"]["Statement"]
        self.assertEqual(statement["Principal"], {"Service": "cloudfront.amazonaws.com"})
        self.assertIn("${PhoneDistribution}", statement["Condition"]["StringEquals"]["AWS:SourceArn"])
        self.assertEqual(resources["Balancer"]["Properties"]["Scheme"], ["IsPhone", "internal", "internet-facing"])

    def test_spa_handler_preserves_static_files_and_query_parameters(self):
        code = resources["PhoneRoutes"]["Properties"]["FunctionCode"]
        paths = ["/", "/area", "/compliance/", "/assets/abc", "/_expo/static/chunk.js", "/favicon.ico"]
        script = code + "\n" + """const paths = JSON.parse(process.argv[1]);
console.log(JSON.stringify(paths.map(uri => handler({request: {uri, querystring: {id: {value:'A'}}}}))));"""
        result = json.loads(subprocess.check_output(["node", "-e", script, json.dumps(paths)]))
        self.assertEqual([r["uri"] for r in result], ["/index.html"] * 3 + paths[3:])
        self.assertTrue(all(r["querystring"] == {"id": {"value": "A"}} for r in result))


if __name__ == "__main__":
    unittest.main()
