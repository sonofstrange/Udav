"""A bidirectional UTF-8 source codec for Python and Udav."""
import codecs
import io
from .translator import to_python, to_udav, _edits, _apply
from .lexicon import PYTHON_TO_UDAV


def decode(data, errors="strict"):
    raw = bytes(data)
    source = raw.decode("utf-8-sig", errors)
    # Normalize physical newline sequences before tokenization.
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    return to_python(source), len(raw)


def encode(text, errors="strict"):
    encoded, _ = codecs.utf_8_encode(to_udav(text), errors)
    return encoded, len(text)


class IncrementalDecoder(codecs.BufferedIncrementalDecoder):
    def _buffer_decode(self, data, errors, final):
        if not final:
            # Translating partial tokens is not safe (triple quotes, f-strings,
            # multiline statements). As with a compiler, buffer the source.
            return "", 0
        return decode(data, errors)


class IncrementalEncoder(codecs.IncrementalEncoder):
    def __init__(self, errors="strict"):
        super().__init__(errors)
        self._source = ""

    def encode(self, input, final=False):
        # TextIOWrapper may never call encode(..., final=True), even on
        # close. Emit every input character immediately, while remembering
        # lexical context (strings, comments, multiline expressions).
        start = len(self._source)
        source = self._source + input
        _, edits = _edits(source, PYTHON_TO_UDAV, reverse=True)
        # Bytes already emitted cannot be revised. In particular, do not
        # translate a name that might still continue in the next write.
        # Such split names stay in Python rather than being corrupted.
        local = [(a - start, b - start, word) for a, b, word in edits
                 if a >= start and (final or b < len(source))]
        data, _ = codecs.utf_8_encode(_apply(input, local), self.errors)
        self._source = "" if final else source
        return data

    def reset(self):
        super().reset()
        self._source = ""

    def setstate(self, state):
        if state != 0:
            raise ValueError("udav encoder does not support nonzero shift states")
        self.reset()


class StreamReader(codecs.StreamReader):
    # CPython's file tokenizer uses the codec stream reader. Translate once
    # then dispense complete lines from an in-memory text stream.
    def __init__(self, stream, errors="strict"):
        super().__init__(stream, errors)
        self._text = None

    def _load(self):
        if self._text is None:
            self._text = io.StringIO(decode(self.stream.read(), self.errors)[0])
        return self._text

    def read(self, size=-1, chars=-1, firstline=False):
        return self._load().read(chars if chars >= 0 else size)

    def readline(self, size=None, keepends=True):
        line = self._load().readline(-1 if size is None else size)
        return line if keepends else line.rstrip("\r\n")

    def readlines(self, sizehint=None, keepends=True):
        lines = self._load().readlines(-1 if sizehint is None else sizehint)
        return lines if keepends else [line.rstrip("\r\n") for line in lines]

    def reset(self):
        super().reset()
        self._text = None


class StreamWriter(codecs.StreamWriter):
    def __init__(self, stream, errors="strict"):
        super().__init__(stream, errors)
        self._encoder = IncrementalEncoder(errors)

    def encode(self, input, errors="strict"):
        self._encoder.errors = errors
        return self._encoder.encode(input), len(input)

    def reset(self):
        self._encoder.reset()
        super().reset()


def codec_info():
    return codecs.CodecInfo(
        name="udav", encode=encode, decode=decode,
        incrementalencoder=IncrementalEncoder,
        incrementaldecoder=IncrementalDecoder,
        streamreader=StreamReader, streamwriter=StreamWriter,
    )
