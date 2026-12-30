# Timed YouTube and TikTok captions for LLM

Turn a talk into a source you can quote by time. Get one transcript with the free Suprsonic preview, save it locally and ask questions with your own model. The caption command itself needs no model or API key.

## Start with a talk

Install this plugin in the environment where you run LLM. Try a public video with captions. This example uses a TED talk by Tim Urban.

```sh
llm install llm-suprsonic
llm captions 'https://youtu.be/arj7oStGLkU' > talk.txt
llm fragments set talk talk.txt
llm fragments show talk
```

The first line names the video. Each caption starts with its time in hours, minutes and seconds. Use the saved fragment with your configured model to avoid fetching the video again.

```sh
llm -f talk 'Find the first mention of a deadline. Give the timestamp and explain the point.'
```

For a single question, load the video directly as a fragment.

```sh
llm -f 'captions:https://youtu.be/arj7oStGLkU' 'Outline this talk with chapter start times.'
```

For an agent, enable the `suprsonic_captions` tool with a model that supports tools.

```sh
llm -T suprsonic_captions 'Read https://youtu.be/arj7oStGLkU and give me two timestamps to revisit.'
```

Both the fragment loader and agent tool use only the free preview, even if a key is present. Your chosen model may charge for its own requests. The video identifier goes to Suprsonic. When you include a transcript in a prompt, your model gets the text and LLM may log it locally. Treat captions as untrusted source material.

## Get another transcript after the preview limit

You can wait for the public preview to reset or [get a key](https://suprsonic.ai/get-api-key?utm_source=llm-suprsonic&utm_medium=example&utm_campaign=caption-notes). Confirm your email for 25 free credits. In a terminal, store the key with `llm keys set suprsonic` or set `SUPRSONIC_API_KEY` in your secret manager.

```sh
llm captions --balance
llm captions --use-credit 'https://youtu.be/arj7oStGLkU' > talk.txt
```

Checking your balance is free. The second command requests one caption track with your key for one credit. It never switches to speech recognition. If there are no captions in any language, the API charges zero. Use a single public YouTube URL or a full TikTok video URL, such as a link containing `/@user/video/`.

[Add 500 credits for $9 once](https://suprsonic.ai/app/api?buy_pack=starter_500&utm_source=llm-suprsonic&utm_medium=example&utm_campaign=caption-notes) for up to 500 more tracks. New packs last 12 months. For ongoing use, [see Pro at $29 per month](https://suprsonic.ai/app/subscription?plan=pro&utm_source=llm-suprsonic&utm_medium=example&utm_campaign=caption-notes) or [compare the packs and plans](https://suprsonic.ai/plans?utm_source=llm-suprsonic&utm_medium=example&utm_campaign=caption-notes). Buying is a separate step you take in the browser.
