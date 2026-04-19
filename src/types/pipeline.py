from dataclasses import dataclass


@dataclass
class ScriptResult:
    text: str
    background_description: str
    mood: str
    word_count: int


@dataclass
class VoiceResult:
    audio_path: str
    duration_seconds: float


@dataclass
class VisualsResult:
    background_path: str
    mouth_closed_path: str
    mouth_open_path: str


@dataclass
class WordTiming:
    word: str
    start_ms: int
    end_ms: int


@dataclass
class SubtitleGroup:
    words: list[WordTiming]
    start_ms: int
    end_ms: int


@dataclass
class SubtitlesResult:
    groups: list[SubtitleGroup]
    word_timings: list[WordTiming]


@dataclass
class OutputResult:
    video_path: str
    resolution: str
    duration_seconds: float


@dataclass
class PipelineContext:
    prompt: str
    work_dir: str
    language: str = "fr"
    script: ScriptResult | None = None
    voice: VoiceResult | None = None
    visuals: VisualsResult | None = None
    subtitles: SubtitlesResult | None = None
    output: OutputResult | None = None
