import hashlib
import tempfile
import unittest
from pathlib import Path

from engine_candidate import ENGINE, LICENSES, PAYLOAD, create_candidate, make_contract, verify_runtime


class EngineCandidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.staged = self.root / "stage"
        self.staged.mkdir()
        self.deps = ("bin/hip/libomp140.x86_64.dll", "bin/hip/amdhip64_7.dll", "bin/.kpack/blas_lib_gfx1151.kpack")
        self.inventory = {"schema": 1, "state": "STAGED_AUDIT_ONLY", "problems": [], "files": {},
                          "nonredistributable_files": [self.deps[0]], "project_commit": "fixture",
                          "source_lock": {}, "external_imports": {"kernel32.dll": "runner_system32_present"}}
        for name in ENGINE + LICENSES + self.deps:
            path = self.staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            content = name.encode()
            path.write_bytes(content)
            self.inventory["files"][name] = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                                              "origin": "engine" if name in ENGINE else
                                              "upstream notice" if name in LICENSES else "runtime dependency"}

    def create(self):
        return create_candidate(self.staged, self.root / "candidate", self.root / "audit/contract.json", self.inventory)

    def test_exact_allowlist_and_read_only_verification(self):
        contract = self.create()
        actual = {p.relative_to(self.root / "candidate").as_posix() for p in (self.root / "candidate").rglob("*") if p.is_file()}
        self.assertEqual(actual, PAYLOAD | {"runtime-contract.json"})
        self.assertEqual(set(contract["local_dependencies"]), set(self.deps))
        self.assertEqual(verify_runtime(self.staged, contract)["state"], "EXACT_DEPENDENCY_MATCH")
        self.assertEqual(verify_runtime(self.staged, contract)["gpu_test"], "NOT_RUN")

    def test_missing_and_changed_local_files(self):
        contract = self.create()
        (self.staged / self.deps[0]).unlink()
        p = self.staged / self.deps[1]
        p.write_bytes(b"x" * p.stat().st_size)
        result = verify_runtime(self.staged, contract)
        self.assertEqual(result["state"], "DEPENDENCY_MISMATCH")
        self.assertEqual(result["files"][self.deps[0]], "MISSING")
        self.assertEqual(result["files"][self.deps[1]], "HASH_MISMATCH")

    def test_incomplete_or_restricted_payload_is_rejected(self):
        self.inventory["problems"] = ["missing"]
        with self.assertRaises(ValueError):
            make_contract(self.inventory)
        self.inventory["problems"] = []
        self.inventory["nonredistributable_files"].append(ENGINE[0])
        with self.assertRaises(ValueError):
            make_contract(self.inventory)

    def test_corrupted_stage_is_rejected_before_output(self):
        (self.staged / ENGINE[0]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            self.create()
        self.assertFalse((self.root / "candidate").exists())

    def test_traversal_and_existing_output_are_rejected(self):
        contract = make_contract(self.inventory)
        contract["local_dependencies"]["bin/hip/../../escape"] = contract["local_dependencies"][self.deps[0]]
        with self.assertRaises(ValueError):
            verify_runtime(self.staged, contract)
        (self.root / "candidate").mkdir()
        with self.assertRaises(ValueError):
            self.create()


if __name__ == "__main__":
    unittest.main()
