# AI, Editions and notifications

[Italiano](../it/ai-editions-notifications.md)

They are all optional and are turned on from the Settings. Without any of the three, Galactic Feed is a feed reader with keyword filters.

- [Editions](#editions)
- [AI](#ai)
- [Notifications](#notifications)

## Editions

An Edition is a newspaper-style selection of news, put together by the server at the times you choose. In **Today**, at the top, there is the latest issue of each Edition that's on, with how many news items it has; it opens with a tap, like an article. Below it is the News feed.

<p align="center">
  <img src="../img/screenshot/en/edizione-telefono-light.webp" width="300" alt="The «The Morning» Edition open on the phone: sources, new items, picked, and the top story">
</p>

In **Settings → Editions** you create one or more Editions, each with its own name, rules and issues:

- **When**: every day, on some days of the week (for example on Monday) or once a month (on the 1st, on the last day, on the first Monday…), at one or more times, in your time zone.
- **What**: without rules, the news for you and what several sources report. With rules (source tags, folders, countries, word groups) only the items that match them: for example «Politica · Italia» with #Politica and Italy, or a Friday «Videogiochi» with the Videogames group.
- **Pick first**: **The most important** (default) or **The most recent**. With the first, every item gets a score: what counts most is how many of your sources report it, then whether it's for you (more with high priority) and whether it has been in the news for over 12 hours; on a tie, the most recent. At most one in five comes from the same source, as long as there are others, and a story reported by several sources enters only once. With the second, the news for you comes first (only that, without rules), then the latest.
- Next to each item of the issue is the reason: «in 5 sources», «for you».
- The preview says how many items it would have now; the maximum number and the period covered are chosen for each Edition.
- **Put together now** prepares an issue right away with the items that arrived since the last one.

If the server was off at the scheduled time, the issue is put together as soon as it starts again. The last 60 issues of each Edition are kept.

### The Edition as a newspaper

By default an Edition is a list of cards. With **How it reads → Newspaper**, in the Edition's sheet, it becomes a newspaper page: masthead, lead story, sections by folder and «In brief». Each news item is a single story, with its sources at the bottom: a tap opens each one's article. The choice applies right away, to the latest issue too.

<p align="center">
  <img src="../img/screenshot/en/giornale-computer-light.webp" width="700" alt="The «The Morning» Edition as a newspaper on the computer: masthead, lead story and a second story beside it">
</p>

- **With AI** each story combines what all your sources report (up to 6), and says where they don't agree. The picture is the largest among the articles'. Like any text written by a model it can contain mistakes: for important matters open the articles.
- **Without AI** the stories are the main article's summary, with the other sources beside it. The same happens when the daily limit runs out.
- **Cost**: one request for the lead, one for each of the next 8 stories and one for every 10 «in brief» items. An issue with 30 items therefore costs 12 requests, which count towards the daily limit; reading it again costs nothing. With a cloud service the articles' texts are sent to the service.
- **Ahead of time**: stories start being written before the scheduled time, 60 minutes by default; the administrator changes it in **Administration → AI → Edition as a newspaper**. A cloud service starts 15 minutes before at most.
- **Slow local models**: the Edition comes out on time anyway. The missing stories show the summary and are completed as soon as they are ready, even while you're reading. The server writes one story at a time and waits up to 15 minutes for each. On a computer without a graphics card an issue can take from a few minutes to over half an hour: choose fewer items or more time ahead. The server asks Ollama for a context of 8192 tokens; for fluent text, try a model with at least 7-8 billion parameters first.

## AI

AI picks the news based on a free description of your interests and writes three-point summaries. The administrator configures it in **Administration → AI**:

- **Local**: [Ollama](https://ollama.com) on a computer on your network, or another server compatible with the OpenAI API. Write the address with `/v1` at the end (for example `http://192.0.2.20:11434/v1`) and the model name (the one you see with `ollama list`). The texts don't leave your home; on a Raspberry Pi it's very slow, better a PC.
- **Cloud**: Anthropic (Claude) or OpenAI, with the service's API key, stored encrypted. The default model for Claude is `claude-opus-5-5`; to pick and summarize news `claude-haiku-5-5` is enough, and costs much less. You pay per use, and the titles and texts of the articles are sent to the service.
- The **daily request limit** caps the spending; **Test the connection** says at once if something is wrong. After an error the server stops for 15 minutes before trying again.

Then each user, in the **Interests**, chooses between keywords, AI or both, describes what they care about and can turn on automatic summaries. The server sends the model the articles of the last 48 hours in batches of 20; each article is rated only once. Summaries and the topic of the relevant articles are written in the language you read in: a summary already written is shared by everyone who reads in that language, and an article read in both languages costs one request per language.

### Source suggestions

With suggestions on, in **Add a source → Ask AI** you pick a category (your word groups, the ones turned on first) or write a topic, and the AI suggests sites and YouTube channels. You can also get there from **Interests**, below each group that is on, and from **Sources** when it's empty. **Follow** adds the source with the category as its tag; **Not interested** removes it from suggestions for good, only for you.

They are **off by default**, because with a cloud service every search costs money. The administrator turns them on in **Administration → AI → Source suggestions** and chooses how many web searches each question may run (5 by default).

- **Web search**: with Anthropic and OpenAI the provider runs it, and it costs about 10 dollars per 1,000 searches, plus tokens. A local model (Ollama) doesn't go online: it suggests the sites it knows, and the app says so. An OpenAI-compatible service must offer the Responses API with the `web_search` tool.
- **Checks**: the server doesn't trust the addresses the AI gives. Each one is opened and dropped if it has no feed, has been still for more than 60 days, has articles that don't cover the topic, or if you already follow it. An address on the local network is never opened, not even when home sources are allowed.
- **Language**: it looks for sources in the interface language; **Sources in English too** adds those.
- **Limit**: each question counts as one request plus one for every web search. The same question within 24 hours reuses the results and costs nothing.
- **Privacy**: the provider gets the topic with the group's words, not the sources you follow.

## Notifications

In **Settings → Notifications** they are turned on for each device. Then you choose the important categories (the folders): you're notified when an item for you arrives, at most once every 10 minutes, and, if you like, when an Edition is ready. The unread count appears on the app icon.

- On iPhone and iPad notifications arrive only in the app added to the Home screen (iOS 16.4 or later), and HTTPS is needed (see [The app on your phone](phone-app.md)).
- The server must be able to reach the browsers' push services (Google, Mozilla, Apple, Microsoft) on the Internet. The content of the notifications is encrypted: those services can't read it.
- The [Android app](android-app.md#notifications) works on its own: it asks the server for news about every 15 minutes, without push services. With a Firebase project they can be [immediate](android-app.md#immediate-notifications).
- The notification key is `vapid.pem` in the data folder: if you lose it, every device must turn them on again.
