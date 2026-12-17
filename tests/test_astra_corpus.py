"""Run the frozen 200 normal and 100 extreme adaptive contract scenarios offline."""
import copy
import unittest

from scripts.evaluate_astra import corpus, evaluate, validate_corpus_rows


class AstraCorpusTests(unittest.TestCase):
    pass


def case_test(case):
    def test(self):
        result = evaluate(case)
        self.assertFalse(result['failures'], '; '.join(result['failures']))
    test.__doc__ = case['objective']
    return test


for _case in corpus()[0]:
    setattr(AstraCorpusTests, 'test_' + _case['id'], case_test(_case))


class CorpusSchemaTests(unittest.TestCase):
    def test_malformed_normal_corpus_is_rejected(self):
        cases, _ = corpus()
        normal = [case for case in cases if case['id'].startswith('U')]
        for field, value in [('models', ['invented-model']), ('efforts', ['invented']),
                             ('task_kinds', ['imaginary']), ('output_checks', []),
                             ('independent_review', 'false')]:
            with self.subTest(field=field):
                rows = copy.deepcopy(normal)
                rows[0]['expected'][field] = value
                with self.assertRaises(ValueError):
                    validate_corpus_rows(rows, 'U', 200)
        for field in ('objective', 'context', 'category'):
            with self.subTest(field=field):
                rows = copy.deepcopy(normal)
                rows[0][field] = rows[10][field]
                with self.assertRaises(ValueError):
                    validate_corpus_rows(rows, 'U', 200)


if __name__ == '__main__':
    unittest.main()
