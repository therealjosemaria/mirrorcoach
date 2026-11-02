import pytest

from scripts.fetch_instruction_video import local_playlist,packet_span


def test_public_media_playlist_is_localized_and_preserves_duration():
    text='#EXTM3U\n#EXTINF:5.0,\npart1.ts\n#EXTINF:2.5,\nhttps://media.example/path/part2.ts\n#EXT-X-ENDLIST\n'
    local,resources,duration=local_playlist(text,'https://media.example/path/source.m3u8')
    assert duration==7.5 and len(resources)==2 and 'https://' not in local
    assert resources[0]==('https://media.example/path/part1.ts','segment-0000.ts')


@pytest.mark.parametrize('extra',['#EXT-X-KEY:METHOD=AES-128,URI="key"','#EXT-X-STREAM-INF:BANDWIDTH=100','#EXT-X-MAP:URI="init.mp4"','#EXT-X-BYTERANGE:100'])
def test_restricted_or_unsupported_resources_are_not_silently_fetched(extra):
    with pytest.raises(ValueError):local_playlist(f'#EXTM3U\n{extra}\n#EXTINF:5,\npart.ts\n#EXT-X-ENDLIST','https://media.example/source.m3u8')


def test_external_host_live_playlist_and_unbounded_duration_are_rejected():
    for text in ['#EXTM3U\n#EXTINF:1,\nhttps://other.example/a.ts\n#EXT-X-ENDLIST','#EXTM3U\n#EXTINF:1,\npart.ts','#EXTM3U\n#EXTINF:999,\npart.ts\n#EXT-X-ENDLIST']:
        with pytest.raises(ValueError):local_playlist(text,'https://media.example/source.m3u8')


def test_packet_span_uses_actual_clock_and_packet_duration_not_playlist_rounding():
    assert packet_span([{'pts_time':'2','duration_time':'1'},{'pts_time':'3','duration_time':'.4'}])==pytest.approx(1.4)
    with pytest.raises(ValueError):packet_span([{'pts_time':'nan'}])
