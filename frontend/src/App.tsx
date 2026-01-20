import { useState } from 'react'
import './App.css'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Loader2, Copy, Check, Youtube } from 'lucide-react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface TranscriptSegment {
  text: string
  start: number
  duration: number
}

interface TranscriptResponse {
  video_id: string
  video_title: string
  video_url: string
  transcript: TranscriptSegment[]
  full_text: string
  available_languages: string[]
}

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

function App() {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [transcript, setTranscript] = useState<TranscriptResponse | null>(null)
  const [selectedLanguage, setSelectedLanguage] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const [showTimestamps, setShowTimestamps] = useState(true)

  const fetchTranscript = async (language?: string) => {
    if (!url.trim()) {
      setError('URLを入力してください')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_URL}/api/transcript`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: url.trim(),
          language: language || selectedLanguage,
        }),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'トランスクリプトの取得に失敗しました')
      }

      const data: TranscriptResponse = await response.json()
      setTranscript(data)
      if (!selectedLanguage && data.available_languages.length > 0) {
        setSelectedLanguage(data.available_languages[0])
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'エラーが発生しました')
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    fetchTranscript()
  }

  const handleLanguageChange = (language: string) => {
    setSelectedLanguage(language)
    fetchTranscript(language)
  }

  const copyToClipboard = async () => {
    if (!transcript) return

    const header = `${transcript.video_title}\n${transcript.video_url}\n\n`
    const transcriptText = showTimestamps
      ? transcript.transcript.map(s => `[${formatTime(s.start)}] ${s.text}`).join('\n')
      : transcript.full_text
    const textToCopy = header + transcriptText

    await navigator.clipboard.writeText(textToCopy)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <Youtube className="w-12 h-12 text-red-500" />
            <h1 className="text-4xl font-bold text-white">YouTube Transcript</h1>
          </div>
          <p className="text-slate-400">YouTube動画のURLを入力して、トランスクリプト（字幕）を取得します</p>
        </div>

        <Card className="mb-6 bg-slate-800 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">動画URL</CardTitle>
            <CardDescription className="text-slate-400">
              YouTube動画のURLまたは動画IDを入力してください
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="flex gap-3">
              <Input
                type="text"
                placeholder="https://www.youtube.com/watch?v=..."
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                className="flex-1 bg-slate-700 border-slate-600 text-white placeholder:text-slate-500"
              />
              <Button type="submit" disabled={loading} className="bg-red-600 hover:bg-red-700">
                {loading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    取得中...
                  </>
                ) : (
                  '取得'
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        {error && (
          <Card className="mb-6 bg-red-900/50 border-red-700">
            <CardContent className="pt-6">
              <p className="text-red-200">{error}</p>
            </CardContent>
          </Card>
        )}

        {transcript && (
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div>
                  <CardTitle className="text-white">トランスクリプト</CardTitle>
                  <CardDescription className="text-slate-400">
                    動画ID: {transcript.video_id}
                  </CardDescription>
                </div>
                <div className="flex items-center gap-3">
                  {transcript.available_languages.length > 0 && (
                    <Select value={selectedLanguage || ''} onValueChange={handleLanguageChange}>
                      <SelectTrigger className="w-32 bg-slate-700 border-slate-600 text-white">
                        <SelectValue placeholder="言語" />
                      </SelectTrigger>
                      <SelectContent className="bg-slate-700 border-slate-600">
                        {transcript.available_languages.map((lang) => (
                          <SelectItem key={lang} value={lang} className="text-white hover:bg-slate-600">
                            {lang}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowTimestamps(!showTimestamps)}
                    className="border-slate-600 text-slate-300 hover:bg-slate-700"
                  >
                    {showTimestamps ? 'タイムスタンプ非表示' : 'タイムスタンプ表示'}
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={copyToClipboard}
                    className="border-slate-600 text-slate-300 hover:bg-slate-700"
                  >
                    {copied ? (
                      <>
                        <Check className="mr-2 h-4 w-4" />
                        コピー済み
                      </>
                    ) : (
                      <>
                        <Copy className="mr-2 h-4 w-4" />
                        コピー
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="bg-slate-900 rounded-lg p-4 max-h-96 overflow-y-auto">
                <div className="mb-4 pb-4 border-b border-slate-700">
                  <h3 className="text-white font-semibold text-lg">{transcript.video_title}</h3>
                  <a href={transcript.video_url} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300 text-sm break-all">
                    {transcript.video_url}
                  </a>
                </div>
                {showTimestamps ? (
                  <div className="space-y-2">
                    {transcript.transcript.map((segment, index) => (
                      <div key={index} className="flex gap-3">
                        <span className="text-slate-500 font-mono text-sm min-w-16">
                          {formatTime(segment.start)}
                        </span>
                        <span className="text-slate-200">{segment.text}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-200 whitespace-pre-wrap leading-relaxed">
                    {transcript.full_text}
                  </p>
                )}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}

export default App
