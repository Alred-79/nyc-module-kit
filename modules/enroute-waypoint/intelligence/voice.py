"""Transcribe short WAV recordings in memory for the shared intake tool."""

import asyncio
from io import BytesIO
import os
import wave


SAMPLE_RATE = 16_000
SAMPLE_WIDTH = 2
CHANNELS = 1
CHUNK_FRAMES = SAMPLE_RATE // 10
MAX_RECORDING_SECONDS = 30
TIMEOUT_SECONDS = 45


async def transcribe_recording(audio_bytes, *, stream_pcm=None):
    """Return plain transcript text, or an empty string if no speech was recognized.

    Accept a mono, 16-bit PCM WAV at 16 kHz up to 30 seconds. Treat the
    returned words as untrusted data. No audio is written to disk or S3.
    An injected async ``stream_pcm(pcm_bytes)`` can replace AWS in tests.
    """
    try:
        with wave.open(BytesIO(audio_bytes), "rb") as recording:
            if (recording.getnchannels(), recording.getsampwidth(), recording.getframerate()) != (
                CHANNELS, SAMPLE_WIDTH, SAMPLE_RATE,
            ):
                raise ValueError("Expected a mono, 16-bit PCM WAV at 16 kHz.")
            frames = recording.getnframes()
            if not 0 < frames <= MAX_RECORDING_SECONDS * SAMPLE_RATE:
                raise ValueError("Recording must contain audio and be at most 30 seconds long.")
            pcm = recording.readframes(frames)
    except (wave.Error, EOFError) as problem:
        raise ValueError("Expected a valid PCM WAV recording.") from problem
    if len(pcm) != frames * SAMPLE_WIDTH * CHANNELS:
        raise ValueError("Recording is incomplete.")
    return await asyncio.wait_for((stream_pcm or _aws_stream_pcm)(pcm), TIMEOUT_SECONDS)


async def _aws_stream_pcm(pcm):
    region = os.environ.get("AWS_REGION")
    if not region:
        raise ValueError("Set AWS_REGION before calling Amazon Transcribe.")

    from aws_sdk_transcribe_streaming import AsyncTranscribeStreamingClient, AsyncTranscribeStreamingConfig
    from aws_sdk_transcribe_streaming.models import (
        AudioEvent, AudioStreamAudioEvent, LanguageCode, MediaEncoding, TranscriptResultStreamTranscriptEvent,
    )
    from smithy_http.aio.crt import AWSCRTHTTPClient

    async def send_audio(stream):
        loop = asyncio.get_running_loop()
        start = loop.time()
        chunk_bytes = CHUNK_FRAMES * SAMPLE_WIDTH * CHANNELS
        try:
            for offset in range(0, len(pcm), chunk_bytes):
                chunk = pcm[offset:offset + chunk_bytes]
                await stream.input_stream.send(AudioStreamAudioEvent(value=AudioEvent(audio_chunk=chunk)))
                audio_seconds = (offset + len(chunk)) / (SAMPLE_WIDTH * CHANNELS * SAMPLE_RATE)
                await asyncio.sleep(max(0, start + audio_seconds - loop.time()))
        finally:
            await stream.input_stream.close()

    async def read_transcript(stream):
        _, output = await stream.await_output()
        if output is None:
            raise RuntimeError("Amazon Transcribe returned no output stream.")
        segments = []
        async for event in output:
            if not isinstance(event, TranscriptResultStreamTranscriptEvent):
                raise RuntimeError(f"Unexpected Amazon Transcribe event: {type(event).__name__}")
            transcript = event.value.transcript
            for result in (transcript.results or []) if transcript else []:
                if result.is_partial is False and result.alternatives:
                    text = result.alternatives[0].transcript
                    if text and text.strip():
                        segments.append(text.strip())
        return " ".join(segments)

    config = await AsyncTranscribeStreamingConfig.resolve(region=region, transport=AWSCRTHTTPClient())
    async with AsyncTranscribeStreamingClient(config=config) as client:
        stream = await client.start_stream_transcription(
            language_code=LanguageCode.EN_US, media_sample_rate_hertz=SAMPLE_RATE, media_encoding=MediaEncoding.PCM,
        )
        async with stream:
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(send_audio(stream))
                transcript = tasks.create_task(read_transcript(stream))
            return transcript.result()
