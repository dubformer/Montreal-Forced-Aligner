from praatio import textgrid as tgio

from montreal_forced_aligner.textgrid import construct_textgrid_output

SPEAKER = "speaker"


class FakeSession:
    """Answers construct_textgrid_output's queries in the order it makes them.

    Each answer is a list of (begin, end, label, speaker, file id) rows ordered
    by file id, as the database returns them.
    """

    def __init__(self, *results):
        self._results = list(results)

    def execute(self, _query):
        return iter(self._results.pop(0))


def export_words(tmp_path, phones, words, file_ids):
    file_batch = {file_id: (f"{file_id:05d}", None, 1.0, None) for file_id in file_ids}
    exported = {}
    for path in construct_textgrid_output(
        FakeSession(phones, words),
        file_batch,
        cleanup_textgrids=False,
        clitic_marker="+",
        output_directory=tmp_path,
        frame_shift=0.01,
    ):
        tg = tgio.openTextgrid(str(path), includeEmptyIntervals=False)
        exported[path.stem] = [entry.label for entry in tg.getTier("words").entries]
    return exported


def test_file_without_words_does_not_take_the_next_files_words(tmp_path):
    phones = [
        (0.1, 0.3, "a", SPEAKER, 1),
        (0.3, 0.5, "b", SPEAKER, 1),
        (0.1, 0.4, "spn", SPEAKER, 2),
        (0.2, 0.4, "c", SPEAKER, 3),
        (0.4, 0.6, "d", SPEAKER, 3),
    ]
    words = [
        (0.1, 0.5, "first", SPEAKER, 1),
        (0.2, 0.4, "third", SPEAKER, 3),
        (0.4, 0.6, "file", SPEAKER, 3),
    ]
    assert export_words(tmp_path, phones, words, (1, 2, 3)) == {
        "00001": ["first"],
        "00002": [],
        "00003": ["third", "file"],
    }


def test_words_of_a_file_without_phones_are_dropped(tmp_path):
    phones = [
        (0.1, 0.3, "a", SPEAKER, 1),
        (0.2, 0.4, "c", SPEAKER, 3),
    ]
    words = [
        (0.1, 0.3, "first", SPEAKER, 1),
        (0.1, 0.3, "orphan", SPEAKER, 2),
        (0.2, 0.4, "third", SPEAKER, 3),
    ]
    assert export_words(tmp_path, phones, words, (1, 2, 3)) == {
        "00001": ["first"],
        "00003": ["third"],
    }
