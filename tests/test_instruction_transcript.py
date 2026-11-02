import pytest

from scripts.transcribe_instruction import subtitle_time,validated_segments


def test_subtitle_clock_rounds_to_milliseconds_without_changing_source_time_basis():
    assert subtitle_time(61.234)=='00:01:01,234'
    assert subtitle_time(3599.9996)=='01:00:00,000'
    with pytest.raises(ValueError):subtitle_time(-1)


def test_transcript_preserves_words_and_marks_uncertainty_without_inventing_labels():
    source=[{'start':1.,'end':2.,'text':'  Sit back. ','avg_logprob':-1.5,'words':[{'word':'Sit','start':1.,'end':1.3}]}]
    result=validated_segments(source,3.)
    assert result[0]['text']=='Sit back.' and result[0]['words']==source[0]['words']
    assert result[0]['uncertainty_flags']==['low_average_log_probability']
    assert 'fault' not in result[0]


def test_future_nonfinite_or_reversed_transcript_timestamps_fail():
    for start,end in [(1.,4.),(2.,1.),(float('nan'),2.)]:
        with pytest.raises(ValueError):validated_segments([{'start':start,'end':end,'text':'cue'}],3.)
