import io
import unittest
from zlib import crc32

from bps import operations as ops
from bps.apply import apply_to_files

import patch


class DirectPatchTests(unittest.TestCase):
    def test_only_verified_bytes_may_be_copied(self):
        # The zeroes in the auxiliary buffer have unknown counterparts in the USA ROM.
        original = b"ABxyCDzw"
        target = b"AB\x00\x00CD\x00\x00ABCD"
        known = b"\x01\x01\0\0\x01\x01\0\0"
        commands = [
            ops.Header(8, 12),
            ops.SourceRead(2),
            ops.SourceRead(2),
            ops.SourceCopy(4, 4),
            ops.TargetCopy(2, 0),
            ops.SourceCopy(2, 4),
            ops.SourceCRC32(crc32(b"AB\0\0CD\0\0")),
            ops.TargetCRC32(crc32(target)),
        ]
        data = patch.encode(commands, known, target, crc32(original))
        result = io.BytesIO()
        apply_to_files(io.BytesIO(data), io.BytesIO(original), result)
        self.assertEqual(result.getvalue(), target)
        self.assertIn(b"CD\0\0", data)
        with self.assertRaises(ValueError):
            patch.verify(data, b"AX\0\0CD\0\0", known, target, crc32(original))
        with self.assertRaises(ValueError):
            patch.verify(data, b"AB\0\0CD\0\0", bytes(8), target, crc32(original))
        with self.assertRaises(ValueError):
            patch.verify(data, b"AB\0\0CD\0\0", known, target, crc32(original) ^ 1)
        patch.verify(data, b"AB\0\0CD\0\0", known, target, crc32(original))

    def test_wrong_english_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            patch.dictionary(bytes(2097152))

    def test_wrong_original_is_rejected(self):
        with self.assertRaises(ValueError):
            patch.check_original(bytes(2097152))


if __name__ == "__main__":
    unittest.main()
