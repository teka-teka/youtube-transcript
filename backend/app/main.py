from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
import re
from typing import Optional
import yt_dlp
import json
import tempfile
import os

app = FastAPI()

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

ytt_api = YouTubeTranscriptApi()


class TranscriptRequest(BaseModel):
    url: str
    language: Optional[str] = None


class TranscriptSegment(BaseModel):
    text: str
    start: float
    duration: float


class TranscriptResponse(BaseModel):
    video_id: str
    video_title: str
    video_url: str
    transcript: list[TranscriptSegment]
    full_text: str
    available_languages: list[str]


def get_video_title(video_id: str) -> str:
    import urllib.request
    import urllib.error
    
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    try:
        req = urllib.request.Request(
            oembed_url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data.get('title', 'Unknown Title')
    except Exception:
        return 'Unknown Title'


def extract_video_id(url: str) -> str:
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError("Invalid YouTube URL or video ID")


def parse_vtt_content(vtt_content: str) -> list[dict]:
    segments = []
    lines = vtt_content.strip().split('\n')
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        if '-->' in line:
            time_parts = line.split('-->')
            start_time = time_parts[0].strip()
            end_time = time_parts[1].strip().split()[0]
            
            start_seconds = parse_vtt_time(start_time)
            end_seconds = parse_vtt_time(end_time)
            duration = end_seconds - start_seconds
            
            i += 1
            text_lines = []
            while i < len(lines) and lines[i].strip() and '-->' not in lines[i]:
                text_line = lines[i].strip()
                if not text_line.isdigit():
                    text_line = re.sub(r'<[^>]+>', '', text_line)
                    if text_line:
                        text_lines.append(text_line)
                i += 1
            
            if text_lines:
                text = ' '.join(text_lines)
                if not segments or segments[-1]['text'] != text:
                    segments.append({
                        'text': text,
                        'start': start_seconds,
                        'duration': duration
                    })
        else:
            i += 1
    
    return segments


def parse_vtt_time(time_str: str) -> float:
    time_str = time_str.strip()
    parts = time_str.replace(',', '.').split(':')
    
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
    elif len(parts) == 2:
        minutes, seconds = parts
        return float(minutes) * 60 + float(seconds)
    else:
        return float(parts[0])


def get_transcript_with_ytdlp(video_id: str, language: Optional[str] = None) -> TranscriptResponse:
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        ydl_opts = {
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['ja', 'en', 'all'],
            'subtitlesformat': 'vtt',
            'skip_download': True,
            'outtmpl': os.path.join(tmpdir, '%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
            },
            'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_title = info.get('title', 'Unknown Title')
            
            available_languages = []
            subtitles = info.get('subtitles', {})
            automatic_captions = info.get('automatic_captions', {})
            
            for lang in subtitles.keys():
                if lang not in available_languages:
                    available_languages.append(lang)
            for lang in automatic_captions.keys():
                if lang not in available_languages:
                    available_languages.append(lang)
            
            target_lang = language
            if not target_lang:
                for lang in ['ja', 'en']:
                    if lang in subtitles or lang in automatic_captions:
                        target_lang = lang
                        break
                if not target_lang and available_languages:
                    target_lang = available_languages[0]
            
            if not target_lang:
                raise Exception("No subtitles available for this video")
            
            vtt_file = None
            for filename in os.listdir(tmpdir):
                if filename.endswith('.vtt') and target_lang in filename:
                    vtt_file = os.path.join(tmpdir, filename)
                    break
            
            if not vtt_file:
                for filename in os.listdir(tmpdir):
                    if filename.endswith('.vtt'):
                        vtt_file = os.path.join(tmpdir, filename)
                        break
            
            if not vtt_file:
                raise Exception(f"Could not find subtitle file for language: {target_lang}")
            
            with open(vtt_file, 'r', encoding='utf-8') as f:
                vtt_content = f.read()
            
            parsed_segments = parse_vtt_content(vtt_content)
            
            segments = [
                TranscriptSegment(
                    text=seg['text'],
                    start=seg['start'],
                    duration=seg['duration']
                )
                for seg in parsed_segments
            ]
            
            full_text = " ".join([seg.text for seg in segments])
            
            return TranscriptResponse(
                video_id=video_id,
                video_title=video_title,
                video_url=url,
                transcript=segments,
                full_text=full_text,
                available_languages=available_languages[:10]
            )


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/api/transcript", response_model=TranscriptResponse)
async def get_transcript(request: TranscriptRequest):
    try:
        video_id = extract_video_id(request.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    try:
        transcript_list = ytt_api.list(video_id)
        available_languages = [t.language_code for t in transcript_list]
        
        if request.language:
            transcript = transcript_list.find_transcript([request.language])
        else:
            try:
                transcript = transcript_list.find_transcript(['ja', 'en'])
            except NoTranscriptFound:
                transcript = transcript_list.find_transcript(available_languages[:1])
        
        transcript_data = transcript.fetch()
        
        segments = [
            TranscriptSegment(
                text=snippet.text,
                start=snippet.start,
                duration=snippet.duration
            )
            for snippet in transcript_data
        ]
        
        full_text = " ".join([segment.text for segment in segments])
        
        video_title = get_video_title(video_id)
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        return TranscriptResponse(
            video_id=video_id,
            video_title=video_title,
            video_url=video_url,
            transcript=segments,
            full_text=full_text,
            available_languages=available_languages
        )
    
    except TranscriptsDisabled:
        raise HTTPException(status_code=400, detail="Transcripts are disabled for this video")
    except NoTranscriptFound:
        raise HTTPException(status_code=404, detail="No transcript found for this video")
    except VideoUnavailable:
        raise HTTPException(status_code=404, detail="Video is unavailable")
    except Exception as e:
        try:
            return get_transcript_with_ytdlp(video_id, request.language)
        except Exception as ytdlp_error:
            raise HTTPException(status_code=500, detail=f"Error fetching transcript: {str(e)}. yt-dlp fallback also failed: {str(ytdlp_error)}")
