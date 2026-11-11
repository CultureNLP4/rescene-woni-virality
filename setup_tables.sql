CREATE TABLE IF NOT EXISTS public.lab_videos (
    video_id text PRIMARY KEY,
    title text,
    channel_title text,
    is_demo boolean DEFAULT false
);

CREATE TABLE IF NOT EXISTS public.lab_comments (
    comment_id text PRIMARY KEY,
    video_id text REFERENCES public.lab_videos(video_id),
    text_raw text,
    published_at timestamptz,
    like_count integer,
    reply_count integer,
    collected_at timestamptz
);