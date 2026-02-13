#!/bin/bash
set -e

VOICE_ID="lfBVYbXnblkOddWFfEIg"
API_KEY="$ELEVEN_LABS_API_KEY"
INPUT_FILE="/Users/dotto/Projects/english/story2_clean.txt"
OUTPUT_FILE="/Users/dotto/Projects/english/story2_narration.mp3"
CHUNK_DIR="/Users/dotto/Projects/english/chunks"
MAX_CHARS=4500

if [ -z "$API_KEY" ]; then
  echo "Error: ELEVEN_LABS_API_KEY not set"
  exit 1
fi

# Clean up any previous chunks
rm -rf "$CHUNK_DIR"
mkdir -p "$CHUNK_DIR"

# Split text into chunks at paragraph boundaries (double newlines)
python3 -c "
import sys

with open('$INPUT_FILE', 'r') as f:
    text = f.read()

# Split on double newlines (paragraph boundaries)
paragraphs = text.split('\n\n')

chunks = []
current_chunk = ''

for para in paragraphs:
    para = para.strip()
    if not para:
        continue
    # If adding this paragraph would exceed limit, save current chunk and start new one
    if len(current_chunk) + len(para) + 2 > $MAX_CHARS and current_chunk:
        chunks.append(current_chunk.strip())
        current_chunk = para
    else:
        if current_chunk:
            current_chunk += '\n\n' + para
        else:
            current_chunk = para

if current_chunk.strip():
    chunks.append(current_chunk.strip())

print(f'Split into {len(chunks)} chunks')
for i, chunk in enumerate(chunks):
    print(f'  Chunk {i+1}: {len(chunk)} chars')
    with open(f'$CHUNK_DIR/chunk_{i:03d}.txt', 'w') as f:
        f.write(chunk)
"

# Count chunks
CHUNK_COUNT=$(ls "$CHUNK_DIR"/chunk_*.txt 2>/dev/null | wc -l | tr -d ' ')
echo "Processing $CHUNK_COUNT chunks..."

# Process each chunk
for chunk_file in "$CHUNK_DIR"/chunk_*.txt; do
    chunk_name=$(basename "$chunk_file" .txt)
    mp3_file="$CHUNK_DIR/${chunk_name}.mp3"

    echo "Narrating $chunk_name ($(wc -c < "$chunk_file" | tr -d ' ') chars)..."

    # Read chunk text
    CHUNK_TEXT=$(cat "$chunk_file")

    # Call ElevenLabs API
    curl -s -X POST \
        "https://api.elevenlabs.io/v1/text-to-speech/$VOICE_ID" \
        -H "xi-api-key: $API_KEY" \
        -H "Content-Type: application/json" \
        -o "$mp3_file" \
        -d "$(python3 -c "
import json, sys
with open('$chunk_file', 'r') as f:
    text = f.read()
print(json.dumps({
    'text': text,
    'model_id': 'eleven_multilingual_v2',
    'voice_settings': {
        'stability': 0.6,
        'similarity_boost': 0.75
    }
}))
")"

    # Check if the output is valid audio (not an error JSON response)
    if file "$mp3_file" | grep -q "JSON\|text\|ASCII"; then
        echo "Error on $chunk_name:"
        cat "$mp3_file"
        echo ""
        exit 1
    fi

    echo "  Done: $(wc -c < "$mp3_file" | tr -d ' ') bytes"
done

echo ""
echo "Concatenating audio files..."

# Create file list for ffmpeg
FILELIST="$CHUNK_DIR/filelist.txt"
> "$FILELIST"
for mp3_file in "$CHUNK_DIR"/chunk_*.mp3; do
    echo "file '$mp3_file'" >> "$FILELIST"
done

# Concatenate with ffmpeg
ffmpeg -y -f concat -safe 0 -i "$FILELIST" -c copy "$OUTPUT_FILE" 2>/dev/null

echo "Output: $OUTPUT_FILE ($(du -h "$OUTPUT_FILE" | cut -f1))"

# Clean up chunks
rm -rf "$CHUNK_DIR"

echo "Done!"
