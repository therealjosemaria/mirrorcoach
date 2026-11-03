from scripts.training.run_knee_pair_probe import CASES, QUESTION, parse_answer


def test_fixed_order_controls_and_answers():
    assert CASES == (('A/B','A','B','second'),('B/A','B','A','first'),
                     ('A/A','A','A','similar'),('B/B','B','B','similar'))
    assert len(CASES)==4


def test_only_declared_labels_and_presentation_normalization_pass():
    assert parse_answer(' Second.\n')=='second'
    assert parse_answer('uncertain')=='uncertain'
    for value in ('The second image.','{"answer":"second"}','second, first','', 'second..'):
        assert parse_answer(value) is None


def test_request_contains_no_source_times_or_correct_case_label():
    assert QUESTION=='Compare the visible knee bend of the same foreground person in images 1 and 2. Which image shows more knee bend? Reply first, second, similar, or uncertain. Do not judge exercise form.'
    assert not any(x in QUESTION for x in ('Healthfx','64.6','67.3','t_Qsj','A/B'))
