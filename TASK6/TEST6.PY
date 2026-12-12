import unittest
import tempfile
import os
import numpy as np

from T6 import (
    choose_window,
    odd_tap_count,
    design_fir,
    filter_signal,
    read_signal,
    save_signal,
    save_coefficients,
)


class TestWindowSelection(unittest.TestCase):
    def test_rectangular(self):
        self.assertEqual(choose_window(10), "rectangular")
        self.assertEqual(choose_window(21), "rectangular")

    def test_hann(self):
        self.assertEqual(choose_window(22), "hann")
        self.assertEqual(choose_window(44), "hann")

    def test_hamming(self):
        self.assertEqual(choose_window(45), "hamming")
        self.assertEqual(choose_window(53), "hamming")

    def test_blackman(self):
        self.assertEqual(choose_window(54), "blackman")
        self.assertEqual(choose_window(80), "blackman")


class TestOddTapCount(unittest.TestCase):
    def test_already_odd(self):
        self.assertEqual(odd_tap_count(5), 5)
        self.assertEqual(odd_tap_count(11.2), 13)

    def test_even_to_odd(self):
        self.assertEqual(odd_tap_count(10), 11)
        self.assertEqual(odd_tap_count(4.1), 5)

    def test_minimum(self):
        self.assertEqual(odd_tap_count(1), 3)
        self.assertEqual(odd_tap_count(0.5), 3)


class TestDesignFIR(unittest.TestCase):
    def test_low_pass_length(self):
        n, c, w = design_fir("low pass", 8000, 50, 500, fc=1500)
        self.assertEqual(len(c), 53)
        self.assertEqual(w, "hamming")
        self.assertTrue(len(c) % 2 == 1)

    def test_high_pass_length(self):
        n, c, w = design_fir("high pass", 8000, 50, 300, fc=1500)
        self.assertEqual(len(c), 89)
        self.assertEqual(w, "hamming")
        self.assertTrue(len(c) % 2 == 1)

    def test_band_pass_length(self):
        n, c, w = design_fir("band pass", 8000, 50, 240, f1=1000, f2=2000)
        self.assertEqual(len(c), 111)
        self.assertEqual(w, "hamming")
        self.assertTrue(len(c) % 2 == 1)

    def test_band_stop_length(self):
        n, c, w = design_fir("band stop", 8000, 50, 240, f1=1000, f2=2000)
        self.assertEqual(len(c), 111)
        self.assertEqual(w, "hamming")
        self.assertTrue(len(c) % 2 == 1)

    def test_symmetry(self):
        for ftype, kwargs in [
            ("low pass", {"fc": 1500}),
            ("high pass", {"fc": 1500}),
            ("band pass", {"f1": 1000, "f2": 2000}),
            ("band stop", {"f1": 1000, "f2": 2000}),
        ]:
            n, c, w = design_fir(ftype, 8000, 50, 400, **kwargs)
            np.testing.assert_allclose(c, c[::-1], rtol=1e-10)

    def test_invalid_fs(self):
        with self.assertRaises(ValueError):
            design_fir("low pass", 0, 50, 500, fc=1500)
        with self.assertRaises(ValueError):
            design_fir("low pass", -100, 50, 500, fc=1500)

    def test_invalid_cutoff_lowpass(self):
        with self.assertRaises(ValueError):
            design_fir("low pass", 8000, 50, 500, fc=5000)

    def test_invalid_cutoff_highpass(self):
        with self.assertRaises(ValueError):
            design_fir("high pass", 8000, 50, 500, fc=50)

    def test_invalid_band(self):
        with self.assertRaises(ValueError):
            design_fir("band pass", 8000, 50, 200, f1=2000, f2=1000)
        with self.assertRaises(ValueError):
            design_fir("band stop", 8000, 50, 200, f1=3800, f2=3900)


class TestFilterSignal(unittest.TestCase):
    def test_convolution_length(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        h = np.array([0.2, 0.5, 0.2])
        in_idx = np.arange(5)
        coef_idx = np.array([-1, 0, 1])
        out_idx, out = filter_signal(in_idx, x, h, coef_idx)
        self.assertEqual(len(out), len(x) + len(h) - 1)
        self.assertEqual(len(out_idx), len(out))

    def test_output_indices(self):
        x = np.ones(10)
        h = np.array([1.0, 1.0, 1.0])
        in_idx = np.arange(10, 20)
        coef_idx = np.array([-1, 0, 1])
        out_idx, out = filter_signal(in_idx, x, h, coef_idx)
        self.assertEqual(out_idx[0], 9)
        self.assertEqual(len(out), 12)


class TestFileIO(unittest.TestCase):
    def test_save_and_read_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sig.txt")
            indices = np.array([0, 1, 2, 3])
            samples = np.array([0.1, 0.2, 0.3, 0.4])
            save_signal(path, indices, samples)
            r_idx, r_samples = read_signal(path)
            np.testing.assert_array_equal(r_idx, indices)
            np.testing.assert_allclose(r_samples, samples, rtol=1e-9)

    def test_save_and_read_coefficients(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "coef.txt")
            indices = np.array([-2, -1, 0, 1, 2])
            coefs = np.array([0.1, 0.2, 0.4, 0.2, 0.1])
            save_coefficients(path, indices, coefs)
            r_idx, r_coefs = read_signal(path)
            np.testing.assert_array_equal(r_idx, indices)
            np.testing.assert_allclose(r_coefs, coefs, rtol=1e-9)

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "empty.txt")
            with open(path, "w") as f:
                f.write("header\nonly text\n")
            with self.assertRaises(ValueError):
                read_signal(path)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_signal("nonexistent_file_xyz.txt")


def Compare_Signals(file_name_1, file_name_2, precision=1e-4):
    try:
        indices1, samples1 = read_signal(file_name_1)
        indices2, samples2 = read_signal(file_name_2)
    except Exception:
        return False
    if (len(samples1) != len(samples2)) or (len(indices1) != len(indices2)):
        return False
    for i in range(len(samples1)):
        if abs(samples1[i] - samples2[i]) > precision:
            return False
        if indices1[i] != indices2[i]:
            return False
    return True


class TestCompareSignals(unittest.TestCase):
    def test_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "a.txt")
            p2 = os.path.join(tmp, "b.txt")
            idx = np.arange(5)
            smp = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
            save_signal(p1, idx, smp)
            save_signal(p2, idx, smp)
            self.assertTrue(Compare_Signals(p1, p2))

    def test_different(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "a.txt")
            p2 = os.path.join(tmp, "b.txt")
            idx = np.arange(5)
            save_signal(p1, idx, np.array([1.0, 2.0, 3.0, 4.0, 5.0]))
            save_signal(p2, idx, np.array([1.0, 2.0, 3.0, 4.0, 9.0]))
            self.assertFalse(Compare_Signals(p1, p2))


def run_tests():
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    raise SystemExit(0 if success else 1)
