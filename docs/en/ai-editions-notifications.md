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

## AI

AI picks the news based on a free description of your interests and writes three-point summaries. The administrator configures it in **Administration → AI**:

- **Local**: [Ollama](https://ollama.com) on a computer on your network, or another server compatible with the OpenAI API. Write the address with `/v1` at the end (for example `http://192.0.2.20:11434/v1`) and the model name (the one you see with `ollama list`). The texts don't leave your home; on a Raspberry Pi it's very slow, better a PC.
- **Cloud**: Anthropic (Claude) or OpenAI, with the service's API key, stored encrypted. The default model for Claude is `claude-opus-5-5`; to pick and summarize news `claude-haiku-5-5` is enough, and costs much less. You pay per use, and the titles and texts of the articles are sent to the service.
- The **daily request limit** caps the spending; **Test the connection** says at once if something is wrong. After an error the server stops for 15 minutes before trying again.

Then each user, in the **Interests**, chooses between keywords, AI or both, describes what they care about and can turn on automatic summaries. The server sends the model the articles of the last 48 hours in batches of 20; each article is rated only once. Summaries and the topic of the relevant articles are written in the language you read in: a summary already written is shared by everyone who reads in that language, and an article read in both languages costs one request per language.

## Notifications

In **Settings → Notifications** they are turned on for each device. Then you choose the important categories (the folders): you're notified when an item for you arrives, at most once every 10 minutes, and, if you like, when an Edition is ready. The unread count appears on the app icon.

- On iPhone and iPad notifications arrive only in the app added to the Home screen (iOS 16.4 or later), and HTTPS is needed (see [The app on your phone](phone-app.md)).
- The server must be able to reach the browsers' push services (Google, Mozilla, Apple, Microsoft) on the Internet. The content of the notifications is encrypted: those services can't read it.
- The notification key is `vapid.pem` in the data folder: if you lose it, every device must turn them on again.
