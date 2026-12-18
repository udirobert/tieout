import unittest

from ple_regrade_prebuilt import with_env_docker_image


class EnvDockerImageInsertionTest(unittest.TestCase):
  def test_insert_before_environment_subtables(self):
    text = """schema_version = "1.3"

[environment]
network_mode = "public"
build_timeout_sec = 3600

[[environment.mcp_servers]]
name = "apps"
"""
    out = with_env_docker_image(text, "img:tag")
    env = out.split("[[environment.mcp_servers]]", 1)[0]
    self.assertIn('docker_image = "img:tag"', env)
    self.assertLess(out.index('docker_image ='), out.index('[[environment.mcp_servers]]'))

  def test_replaces_existing_value(self):
    text = """[environment]
docker_image = "old:tag"
network_mode = "public"
"""
    out = with_env_docker_image(text, "new:tag")
    self.assertIn('docker_image = "new:tag"', out)
    self.assertNotIn('docker_image = "old:tag"', out)

  def test_requires_environment_table(self):
    with self.assertRaises(ValueError):
      with_env_docker_image("[task]\nname = 'x'\n", "img:tag")


if __name__ == "__main__":
  unittest.main()
