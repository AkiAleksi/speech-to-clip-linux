# Speech to Clip — Linux

Äänestä tekstiksi -työkalu Linux Mint / Cinnamon -ympäristöön (X11).
Python-toteutus alkuperäisestä macOS-sovelluksesta [Latentti/speech-to-clip](https://github.com/Latentti/speech-to-clip).

## Idea

Paina pikanäppäintä → puhu → teksti ilmestyy automaattisesti aktiiviseen tekstikenttään
(Claude-chat, Slack, sähköposti, editori, terminaali).

## Ominaisuudet

- **Globaali pikanäppäin** (oletus `Ctrl+Alt+Space`) nauhoituksen aloittamiseen ja lopettamiseen
- **OpenAI-transkriptio** (`whisper-1` / `gpt-4o-transcribe`) — erittäin tarkka, myös suomeksi (vaatii API-avaimen ja verkkoyhteyden)
- **Älykäs liittäminen** — tunnistaa terminaalit ja VS Coden, kirjoittaa tekstin merkki kerrallaan (`xdotool type`); muissa ikkunoissa nopea `Ctrl+V`
- **Kohdeikkunan muisti** — liittää aina siihen kenttään johon kursori osoitti hotkeyn painalluksen hetkellä
- **Leikepöytä varmuuskopiona** (`xclip`) — jos auto-paste epäonnistuu, teksti on aina saatavilla `Ctrl+V`:llä
- **Työpöytäilmoitukset** (`notify-send`) — popup kertoo nauhoituksen ja transkription tilan
- **Systray-ikoni** Cinnamon-paneeliin (Quit-valikko)
- **Autostart** XDG-autostartin kautta — käynnistyy hiljaa kirjautuessa

## Vaatimukset

- Linux Mint / Cinnamon, **X11**-sessio (ei Wayland — `xdotool` ei toimi Waylandissa)
- Python 3.10+
- OpenAI API -avain ([platform.openai.com](https://platform.openai.com/api-keys))

## Asennus

### 1. Järjestelmäriippuvuudet

```bash
sudo apt install xdotool xclip portaudio19-dev python3-venv \
    gir1.2-ayatanaappindicator3-0.1 gir1.2-xapp-1.0 libnotify-bin
```

### 2. Python-ympäristö

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

`--system-site-packages` tarvitaan, jotta venv löytää järjestelmän `python3-gi`:n (tarjotin-ikonia varten).

### 3. API-avain

Lisää avain `~/.profile`-tiedostoon (tai vastaavaan shell init -fileen), jotta autostart perii sen:

```bash
export OPENAI_API_KEY="sk-..."
```

Kirjaudu ulos ja takaisin sisään, jotta muuttuja päivittyy sessioon. Vaihtoehtoisesti voit tallentaa avaimen suoraan `config.toml`:iin (ks. alla) — env-muuttuja voittaa configin.

### 4. Ensimmäinen käynnistys

```bash
.venv/bin/python -m stt run
```

## Käyttö

1. Klikkaa tekstikenttään (missä tahansa appissa)
2. `Ctrl+Alt+Space` — nauhoita
3. Puhu
4. `Ctrl+Alt+Space` — lopeta → teksti ilmestyy kenttään

## Autostart (käynnistys kirjautuessa)

```bash
scripts/install-autostart.sh
```

Tämä generoi `~/.config/autostart/speech-to-clip.desktop`:n polut juuri tämän klooniksesi mukaan. Voit hallita autostartia myös Cinnamonin *Startup Applications* -valikosta, tai poistaa: `rm ~/.config/autostart/speech-to-clip.desktop`.

Päivittäinen hallinta:

| Komento | Mitä tekee |
|---|---|
| `scripts/run-daemon.sh` | käynnistä daemon (lokit `~/.cache/speech-to-clip/daemon.log`) |
| `pkill -f "python -m stt run"` | pysäytä daemon |
| `tail -f ~/.cache/speech-to-clip/daemon.log` | seuraa lokia |

## Konfiguraatio

`~/.config/speech-to-clip/config.toml` (luodaan käsin tai sovellus toimii oletuksilla):

```toml
# OpenAI-transkriptiomalli: "whisper-1" | "gpt-4o-transcribe" | "gpt-4o-mini-transcribe"
model = "whisper-1"

# API-avain. Vaihtoehto: jätä pois ja aseta OPENAI_API_KEY ympäristömuuttujaksi.
# api_key = "sk-..."

# Kieli (ISO 639-1)
language = "fi"

# Globaali pikanäppäin (pynput-syntaksi)
hotkey = "<ctrl>+<alt>+<space>"

# Liittyykö aktiiviseen ikkunaan automaattisesti
auto_paste = true
```

## Komennot

| Komento | Käyttö |
|---|---|
| `python -m stt run` | daemon (hotkey + tray + auto-paste) |
| `python -m stt record --seconds 5 --no-paste` | CLI-testi yhdelle nauhoitukselle |
| `python -m stt record` | CLI, paina Enter lopettaaksesi |
| `python -m stt devices` | listaa äänikortit |

## Rajoitukset

- **X11 only** — `xdotool` ei toimi Waylandissa
- **Cinnamonin tarjotin-appletti** ei piirrä ikonia uudelleen värinvaihdoksista → tilapalaute tulee työpöytäilmoituksilla eikä ikonin värillä
- Nauhoituspituus rajattu `max_recording_seconds` (oletus 120 s)

## Arkkitehtuuri

```
stt/
├── __main__.py      # CLI entry point (record / run / devices)
├── app.py           # daemon: hotkey → record → transcribe → paste
├── recorder.py      # sounddevice-pohjainen mikrofoninauhoitus
├── transcriber.py   # OpenAI audio transcriptions -kutsu
├── paster.py        # xclip + xdotool (paste/type auto-detect)
├── hotkey.py        # pynput-pohjainen globaali hotkey
├── tray.py          # XApp.StatusIcon tarjotin
└── config.py        # TOML-konfiguraatio
```

## Lisenssi

MIT
