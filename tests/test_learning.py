import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from unittest.mock import patch

from security_plus_engine.history import create_attempt_record, save_history, load_history
from security_plus_engine.learning import learning_state, order_for_review
from security_plus_engine.main import QUESTIONS, run_quiz
from security_plus_engine.question_bank import load_question_bank
from security_plus_engine.main import Question

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
CID = '2.1-C01'


def row(qid='Q0004', when=T0, confidence='sure', correct=True, cid=CID):
    # cycle 7 (engine-notes section 19): a record carries the learner's answer, as every writer stores it; the shared
    # verdict re-derives correctness from it (a correct=True row without an answer is never positive evidence)
    key = next((q.correct_answer for q in QUESTIONS if q.question_id == qid), 1)
    return dict(question_id=qid, concept_id=cid, timestamp=when.isoformat(), confidence=confidence, correct=correct,
                answer=key if correct else key % 4 + 1)


def _item_of(cid):
    return next(q.question_id for q in QUESTIONS if q.concept_id == cid and q.purpose == "assessment")


def state(rows, now=T0):
    return learning_state(rows, {CID}, now, context=_ctx(rows, now))[CID]


class TestLearning(unittest.TestCase):
    def test_intervals_and_due_boundary(self):
        rows = [row()]
        for days, expected in [(1, 3), (4, 7), (11, 14), (25, 30), (55, 30)]:
            now = T0 + timedelta(days=days)
            rows.append(row(when=now))
            result = state(rows, now)['questions']['Q0004']
            self.assertEqual(result['due'], now + timedelta(days=expected))
        self.assertEqual(state(rows, now)['status'], 'learning')  # Still one memorized item.

    def test_confidence_grading_and_wrong_sure_reset(self):
        for confidence, correct, interval in [('sure', True, timedelta(days=1)), ('unsure', True, timedelta(days=1)), ('guess', True, timedelta(minutes=10)), (None, True, timedelta(days=1)), ('sure', False, timedelta(minutes=10))]:
            with self.subTest(confidence=confidence, correct=correct):
                evidence = state([row(confidence=confidence, correct=correct)])['questions']['Q0004']
                self.assertEqual(evidence['due'], T0 + interval)
                self.assertEqual(evidence['stage'], int(correct and confidence == 'sure'))
        rows = [row(), row(when=T0+timedelta(days=1)), row(when=T0+timedelta(days=2), correct=False)]
        self.assertEqual(state(rows, T0+timedelta(days=2))['questions']['Q0004']['stage'], 0)

    def test_early_repeats_cannot_grow_interval_or_refresh_mastery(self):
        rows = [row(), row(when=T0+timedelta(hours=1))]
        evidence = state(rows, T0+timedelta(hours=1))['questions']['Q0004']
        self.assertEqual(evidence['stage'], 1)
        self.assertEqual(evidence['due'], T0+timedelta(days=1))
        self.assertEqual(evidence['strong_at'], T0)

    def test_early_weaker_response_cannot_postpone_existing_review(self):
        # Regression: an early unsure answer after a wrong one previously moved review
        # from 10 minutes to ~1 day, later than an early sure answer would.
        for confidence in ('sure', 'unsure', None):
            with self.subTest(confidence=confidence):
                rows = [row(correct=False), row(when=T0+timedelta(minutes=1), confidence=confidence)]
                evidence = state(rows, T0+timedelta(minutes=1))['questions']['Q0004']
                self.assertEqual(evidence['due'], T0+timedelta(minutes=10))
                self.assertEqual(evidence['stage'], 0)
        # Early weaker answers before a long due date still shorten it.
        rows = [row(), row(when=T0+timedelta(days=1)), row(when=T0+timedelta(days=2), confidence='unsure')]
        self.assertEqual(state(rows, T0+timedelta(days=2))['questions']['Q0004']['due'], T0+timedelta(days=3))
        rows[-1] = row(when=T0+timedelta(days=2), correct=False)
        self.assertEqual(state(rows, T0+timedelta(days=2))['questions']['Q0004']['due'], T0+timedelta(days=2, minutes=10))
        # On-time answers are unaffected: a due unsure answer schedules a fresh day.
        rows = [row(correct=False), row(when=T0+timedelta(minutes=10), confidence='unsure')]
        self.assertEqual(state(rows, T0+timedelta(minutes=10))['questions']['Q0004']['due'], T0+timedelta(days=1, minutes=10))

    def test_support_window_boundaries(self):
        rows = [row(), row(qid='Q0024', when=T0+timedelta(days=1))]
        self.assertEqual(state(rows, T0+timedelta(days=30))['status'], 'supported')
        self.assertEqual(state(rows, T0+timedelta(days=30, seconds=1))['status'], 'learning')
        rows = [row(), row(qid='Q0024', when=T0+timedelta(days=1, seconds=-1))]
        self.assertEqual(state(rows, T0+timedelta(days=1))['status'], 'learning')

    def test_concept_requires_distinct_questions_separated_in_time(self):
        rows = [row(), row(qid='Q0024')]
        self.assertEqual(state(rows)['status'], 'learning')
        # CDX3 (engine-notes section 16, intended change): the spread must come from evidence the shared rule
        # accepts. Re-answering Q0024 one day after its key was shown is a revealed repeat (exposure only), so it can
        # no longer supply the spread; a delayed retrieval >= retention_gap_days (7) later can.
        rows.append(row(qid='Q0024', when=T0+timedelta(days=1)))
        self.assertEqual(state(rows, T0+timedelta(days=1))['status'], 'learning')
        rows.append(row(qid='Q0024', when=T0+timedelta(days=8)))
        self.assertEqual(state(rows, T0+timedelta(days=8))['status'], 'supported')
        self.assertEqual(state(rows, T0+timedelta(days=32))['status'], 'learning')
        rows.append(row(qid='Q0024', when=T0+timedelta(days=9), confidence='guess'))
        self.assertEqual(state(rows, T0+timedelta(days=9))['status'], 'learning')

    def test_legacy_unknown_confidence_never_becomes_mastery(self):
        rows = [row(confidence=None), row(qid='Q0024', when=T0+timedelta(days=2))]
        del rows[0]['confidence']
        before = deepcopy(rows)
        result = state(rows, T0+timedelta(days=2))
        self.assertIsNone(result['questions']['Q0004']['confidence'])
        self.assertEqual(result['status'], 'learning')
        self.assertEqual(rows, before)

    def test_replay_orders_timestamps_and_ignores_invalid_or_future_dates(self):
        rows = [row(), row(when=T0+timedelta(days=1))]
        self.assertEqual(state(rows, T0+timedelta(days=1)), state(rows[::-1], T0+timedelta(days=1)))
        invalid = [dict(row(), timestamp='bad'), dict(row(), timestamp='2026-01-01'), row(when=T0+timedelta(days=10))]
        self.assertEqual(learning_state(invalid, {CID}, T0, context=_ctx(invalid, T0)), {})
        with self.assertRaises(ValueError):
            learning_state([], {CID}, datetime(2026, 1, 1), context=_ctx([], T0))

    def test_alias_and_revision_boundaries_apply_to_scheduling(self):
        # round 13 (Q5/K2): each row is on an item of the concept it names (a mismatched concept is now rejected and
        # never schedules); the alias 4.1-C01 folds to 4.5-C01 (Q0001), the revised 1.2-C15 row predates revision 2
        rows = [row(qid=_item_of('4.5-C01'), cid='4.1-C01'), row(qid=_item_of('1.2-C15'), cid='1.2-C15')]
        result = learning_state(rows, {'4.5-C01', '1.2-C15'}, T0, context=_ctx(rows, T0))
        self.assertIn('4.5-C01', result)
        self.assertNotIn('1.2-C15', result)
        rows[1]['concept_revision'] = 2
        self.assertIn('1.2-C15', learning_state(rows, {'4.5-C01', '1.2-C15'}, T0, context=_ctx(rows, T0)))

    def test_adaptive_due_new_and_future_order(self):
        q = next(q for q in QUESTIONS if q.question_id == 'Q0004')
        unseen = replace(q, question_id='unseen', concept_id='2.1-C02')
        future = replace(q, question_id='future')
        # round 13 (owner Q5): the stored answer is the canonical fact: the 'future' double's row carries ITS key
        rows = [row(correct=False), dict(row(qid='future'), answer=future.correct_answer)]
        ordered = order_for_review([future, q, unseen], rows, {}, T0+timedelta(minutes=10))
        self.assertEqual([q.question_id for q in ordered], ['unseen', 'Q0004', 'future'])

    def test_attempt_roundtrip_is_atomic_including_confidence_and_evidence(self):
        for confidence in ['sure', 'unsure', 'guess', None]:
            attempt = create_attempt_record(QUESTIONS[0], 2, True, confidence)
            with TemporaryDirectory() as directory:
                path = Path(directory)/'history.json'
                save_history([attempt], path)
                self.assertEqual(load_history(path), [attempt])
                changed = dict(attempt, confidence='guess')
                with patch('security_plus_engine.history.os.replace', side_effect=OSError('failure')):
                    with self.assertRaises(OSError):
                        save_history([changed], path)
                self.assertEqual(load_history(path), [attempt])
                self.assertEqual(list(path.parent.glob('*.tmp')), [])
        with self.assertRaises(ValueError):
            create_attempt_record(QUESTIONS[0], 2, True, 'certain')

    def test_quiz_confidence_validated_and_saved_before_reveal(self):
        output = StringIO()
        def answer(prompt):
            self.assertNotIn('Correct!', output.getvalue())
            self.assertNotIn('Explanation:', output.getvalue())
            return next(inputs)
        inputs = iter(['2', 'invalid', ' SURE '])
        def save(rows, attempt=None):
            self.assertNotIn('Correct!', output.getvalue())
            self.assertEqual(rows[-1]['confidence'], 'sure')
            self.assertTrue(rows[-1]['mastery_evidence']['sure_correct'])
        with patch('security_plus_engine.main.load_history', return_value=[]), patch('security_plus_engine.main.save_quiz_attempt', side_effect=save) as saved, patch('builtins.input', side_effect=answer), patch('sys.stdout', output):
            run_quiz(limit=1)
        saved.assert_called_once()
        for reason in QUESTIONS[0].option_explanations:
            self.assertIn(reason, output.getvalue())

    def test_confidence_numeric_and_text_inputs_normalize_before_feedback(self):
        cases = [('1', 'sure'), ('2', 'unsure'), ('3', 'guess'),
                 (' SuRe ', 'sure'), ('UNSURE', 'unsure'), ('gUeSs', 'guess'),
                 (' 2 ', 'unsure')]
        prompt = 'Confidence (1 = sure, 2 = unsure, 3 = guess): '
        for entered, expected in cases:
            with self.subTest(entered=entered):
                output = StringIO()
                def save(rows, attempt=None):
                    self.assertNotIn('Correct!', output.getvalue())
                    self.assertNotIn('Explanation:', output.getvalue())
                    self.assertEqual(rows[-1]['confidence'], expected)
                    self.assertEqual(rows[-1]['mastery_evidence']['sure_correct'], expected == 'sure')
                with patch('security_plus_engine.main.load_history', return_value=[]), patch('security_plus_engine.main.save_quiz_attempt', side_effect=save) as saved, patch('builtins.input', side_effect=['2', entered]) as inputs, patch('sys.stdout', output):
                    run_quiz(limit=1)
                self.assertEqual(inputs.call_args_list[-1].args, (prompt,))
                saved.assert_called_once()
                self.assertIn('Correct!', output.getvalue())

    def test_invalid_confidence_inputs_retry_until_numeric_choice(self):
        output = StringIO()
        with patch('security_plus_engine.main.load_history', return_value=[]), patch('security_plus_engine.main.save_quiz_attempt') as saved, patch('builtins.input', side_effect=['2', '', '0', '4', '1.0', 'certain', '3']) as inputs, patch('sys.stdout', output):
            run_quiz(limit=1)
        self.assertEqual(inputs.call_count, 7)
        self.assertEqual(output.getvalue().count('Please enter 1, 2, 3, sure, unsure, or guess.'), 5)
        saved.assert_called_once()
        self.assertEqual(saved.call_args.args[0][-1]['confidence'], 'guess')
        self.assertFalse(saved.call_args.args[0][-1]['mastery_evidence']['sure_correct'])

    def test_interrupt_during_confidence_does_not_save_incomplete_answer(self):
        with patch('security_plus_engine.main.load_history', return_value=[]), patch('security_plus_engine.main.save_quiz_attempt') as saved, patch('builtins.input', side_effect=['2', KeyboardInterrupt]), patch('sys.stdout', StringIO()):
            with self.assertRaises(KeyboardInterrupt):
                run_quiz(limit=1)
        saved.assert_not_called()

    def test_bank_option_schema_and_legacy_records(self):
        from dataclasses import asdict
        record = asdict(QUESTIONS[0])
        with TemporaryDirectory() as directory:
            path = Path(directory)/'domain_4.json'
            for invalid in [None, 'reason', [], ['x']*3, ['x', 'x', 'x', '']]:
                path.write_text(json.dumps([dict(record, option_explanations=invalid)]))
                with self.assertRaisesRegex(ValueError, 'option_explanations'):
                    load_question_bank(Path(directory), Question)
            record.pop('option_explanations')
            record.pop('selection_explanation')
            path.write_text(json.dumps([record]))
            self.assertEqual(load_question_bank(Path(directory), Question)[0].option_explanations, [])

    def test_all_production_options_and_selection_cues_explained(self):
        # 33 original + 1.1 (Q0034-Q0053) + 1.2 Part A (Q0054-Q0095) + 1.2 Part B (Q0096-Q0131)
        # + knowledge checks for 1.1 (Q0132-Q0142) and 1.2 (Q0143-Q0183), then 1.3 (Q0184-Q0241) and 1.4 Part A (Q0242-Q0290) Part B (Q0291-Q0334), Part C (Q0335-Q0379), then 4.8 (Q0380-Q0443) 4.9 (Q0444-Q0478) 4.4 (Q0479-Q0540) 4.2 (Q0541-Q0572) 4.7 (Q0573-Q0635) 4.3 (Q0636-Q0734) 4.5 (Q0735-Q0830) 4.1 (Q0831-Q0929) 4.6 (Q0930-Q1037) 2.1 (Q1038-Q1094) 2.2 (Q1095-Q1184) 2.3 (Q1185-Q1253) 2.4 (Q1254-Q1373), 2.5 (Q1374-Q1433) and 5.1 (Q1434-Q1532).
        from tests.test_curriculum import installed_batch_ids
        self.assertEqual(len(QUESTIONS), 2623 + len(installed_batch_ids()))  # + Q2351-Q2611 hard bank + Q2612-Q2623 (C2-N1) + manifest batches
        self.assertTrue({f'Q{n:04d}' for n in range(1, 34)} <= {q.question_id for q in QUESTIONS})
        for q in QUESTIONS:
            self.assertEqual(len(q.option_explanations), len(q.options), q.question_id)
            self.assertTrue(all(reason.strip() for reason in q.option_explanations))
            if any(cue in q.prompt for cue in ['BEST', 'MOST', 'FIRST']):
                self.assertTrue(q.selection_explanation, q.question_id)
        first = next(q for q in QUESTIONS if q.question_id == 'Q0023')
        self.assertIn('not a universal', first.selection_explanation)

    def test_save_failure_stops_before_answer_feedback(self):
        output = StringIO()
        with patch('security_plus_engine.main.load_history', return_value=[]), patch('security_plus_engine.main.save_quiz_attempt', side_effect=OSError('disk failure')), patch('builtins.input', side_effect=['0', '2', 'guess']), patch('sys.stdout', output):
            with self.assertRaises(OSError):
                run_quiz(limit=1)
        self.assertIn('Please enter a number', output.getvalue())
        self.assertNotIn('Correct!', output.getvalue())
        self.assertNotIn('Explanation:', output.getvalue())

    def test_selected_option_distinctions_from_reviewed_sources(self):
        # Independent bounded facts; completeness tests alone cannot detect a role swap.
        expected = {
            'Q0001': {1: ['files'], 2: ['HTTP', 'TLS'], 3: ['terminal'], 4: ['monitors', 'not a web']},
            'Q0002': {1: ['divides', 'tasks'], 2: ['permissions', 'necessary'], 3: ['evidence'], 4: ['removes restrictions']},
            'Q0003': {1: ['public/private'], 2: ['not reversible'], 3: ['same secret'], 4: ['signing', 'verification', 'not shared-key']},
            'Q0014': {1: ['does not establish'], 2: ['remains external'], 3: ['do not turn'], 4: ['not evidence']},
            'Q0029': {1: ['nonmonetary'], 2: ['disclosure', 'cancellation', 'blackmail'], 3: ['more specific'], 4: ['does not make']},
            'Q0032': {2: ['war', 'motive', 'disruption', 'effect']},
            'Q0033': {1: ['resources', 'unproven'], 2: ['not exclusive'], 3: ['many skill'], 4: ['does not establish']},
        }
        bank = {q.question_id: q for q in QUESTIONS}
        for qid, options in expected.items():
            for number, facts in options.items():
                for fact in facts:
                    with self.subTest(question=qid, option=number, fact=fact):
                        self.assertIn(fact.lower(), bank[qid].option_explanations[number-1].lower())
