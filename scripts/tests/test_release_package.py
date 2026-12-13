"""Release packaging metadata and outputs for the supported PlatformIO environments."""
import os
import sys
import tempfile
import unittest
from argparse import Namespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import release_package  # noqa: E402


class ReleasePackageTest(unittest.TestCase):
    def test_no_psram_s3_has_distinct_package_and_ota_names(self):
        env = "esp32-s3-no-psram"
        self.assertIn(env, release_package.BOARDS)
        self.assertEqual("esp32-nut-v1.2.3-esp32-s3-no-psram.zip",
                         release_package.zip_name(env, "v1.2.3"))
        self.assertEqual("esp32-nut-v1.2.3-esp32-s3-no-psram-ota.bin",
                         release_package.ota_name(env, "v1.2.3"))
        self.assertFalse(release_package.BOARDS[env].get("root_manifest"))

    def test_no_psram_s3_package_contains_firmware_and_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            build_dir = os.path.join(temp_dir, "build")
            output_dir = os.path.join(temp_dir, "package")
            zip_dir = os.path.join(temp_dir, "dist")
            os.makedirs(build_dir)
            for filename in release_package.BUILD_FILES:
                with open(os.path.join(build_dir, filename), "wb") as output:
                    output.write(filename.encode())
            boot_app0 = os.path.join(temp_dir, "boot_app0.bin")
            with open(boot_app0, "wb") as output:
                output.write(b"boot_app0")

            args = Namespace(
                env="esp32-s3-no-psram",
                version="v1.2.3",
                build_dir=build_dir,
                out=output_dir,
                zip_dir=zip_dir,
                boot_app0=boot_app0,
            )
            release_package.package(args)

            self.assertTrue(os.path.isfile(os.path.join(
                zip_dir, "esp32-nut-v1.2.3-esp32-s3-no-psram.zip")))
            ota_path = os.path.join(zip_dir, "esp32-nut-v1.2.3-esp32-s3-no-psram-ota.bin")
            with open(ota_path, "rb") as ota:
                self.assertEqual(b"firmware.bin", ota.read())
            self.assertTrue(os.path.isfile(os.path.join(output_dir, "manifest.json")))


if __name__ == "__main__":
    unittest.main()
