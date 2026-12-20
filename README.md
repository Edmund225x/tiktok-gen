# TikTok Gen

A Discord bot that creates short, Reddit-story-style videos. You can give the bot any idea and theme from horror, to AITA, etc. It writes a story from a title (OpenAI + Pinecone), voices it with ElevenLabs, adds word-by-word subtitles and a title card over a background video, then posts the finished video to Slack.

## Video walkthroughs (Loom)

- Setting up the virtualenv: https://www.loom.com/share/cc10d89755334a8bbdb5cdf77af0c013?sid=4cbce67f-b3ba-42db-bbb4-bba648329937
- Running it with multiple accounts: https://www.loom.com/share/ffd9070a449a46bbaaff41e1153027af?sid=ef4a40fe-59af-4d5a-b58c-89200e65a5e7
- Things to keep in mind: https://www.loom.com/share/e6a4c805225c470db0ffcbff193edc62?sid=1fb43fcf-2157-4c09-baec-5b55a55b2ddf

## Setup

### Step 1: Install external apps

- **ImageMagick** (image editing): https://www.youtube.com/watch?v=rszmpxNG67M. It may not be needed on macOS, but if you get an error, this could be the cause.
- **FFmpeg** (video editing): https://www.youtube.com/watch?v=dJ8y-VlMNAo

### Step 2: Set up the repo

1. Create a virtual environment: `virtualenv venv`
2. Activate it:
   - Windows: `venv\Scripts\activate`
   - macOS/Linux: `source venv/bin/activate`
3. Make sure you're back in the project's main folder.

### Step 3: Install dependencies

With the virtual environment active, run:

```
pip3 install -r ./requirements.txt
```

This can take a while.

### Step 4: Add your keys

Copy `.env.example` to `.env` and fill in your API keys and tokens. Never commit `.env`.

## Project layout

- `music/`: background music (`default.mp3`, `horror.mp3`, `music_christmas.mp3`)
- `knowledge_base/`: example Reddit stories that are loaded into Pinecone for the script generator
- `title_templates/`: title card templates (PSD sources and PNG exports) to upload with `!send`
- `stories/`: example story scripts you can pass to `!make`
- `background_videos/`: put your gameplay videos here (not included, too large)
- `Creepster-Regular.ttf`, `TitanOne-Regular.ttf`: subtitle fonts for the `horror` and `default` themes

## Running TikTok Gen

Start the bot:

```
python discordapp.py
```

### Discord commands

```
!make <video_path> <title_for_script_generator> <story_.txt_file> <theme> <folder_number>
```

If you use a title for the script generator, the .txt file must be `none`, and vice versa. Themes are `horror` or `default`.

```
!make c:/work/video.mkv "Ghost stories in Alabama about thieves in an asylum" none horror 1
!make c:/work/video.mkv none horror_in_alabama.txt horror 2
```

- `!add` creates a new account. It takes your Discord user ID and creates an entry in the MongoDB database.
- `!reset` resets the video time counter.
- `!send <folder_number>` with images attached uploads the title template images for your account. They must be a specific resolution.
- `!example` shows an example of each command.
