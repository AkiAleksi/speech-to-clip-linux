# Speech to Clip — Linux

Äänestä tekstiksi -työkalu Linuxille (erityisesti Linux Mint / Cinnamon / X11).
Python-toteutus alkuperäisestä macOS-sovelluksesta [Latentti/speech-to-clip](https://github.com/Latentti/speech-to-clip).

## Idea

Paina pikanäppäintä → puhu → teksti ilmestyy automaattisesti aktiiviseen tekstikenttään
(esim. Claude-chat, Slack, sähköposti, editori).

## Suunniteltu toiminnallisuus

- Globaali pikanäppäin nauhoituksen aloittamiseen ja lopettamiseen
- Äänen nauhoitus mikrofonista
- Transkriptio OpenAI Whisper API:lla (myöhemmin myös paikallinen Whisper)
- Valinnainen AI-oikoluku (GPT-4o-mini)
- Automaattinen liittäminen aktiiviseen ikkunaan (`xdotool`) + varmuuskopiona leikepöydälle (`xclip`)
- Systray-ikoni Cinnamon-paneeliin

## Status

Suunnitteluvaiheessa — ei vielä toimivaa koodia.

## Lisenssi

MIT
