# How to write the bio

Load this before drafting `<slug>-bio.md`.

## File layout (check_bio.py checks it)

```
# <Full name exactly as the task name>
**<Job title>** · <Department>

## Short bio
<1 or 2 sentences, at most 30 words>

## Full bio
<120 to 180 words, 2 or 3 short paragraphs>

## Headshot alt text
<"<Full name>, <Job title> at WISE", at most 125 characters>

## Source
ClickUp form response: <task URL, or the saved file name when there is no URL>
Headshot: <slug>-headshot.webp (800 px), <slug>-headshot.jpg, <slug>-headshot-400.webp
```

## Voice

- Third person, present tense, warm and plain. Write it the way a colleague would introduce them to a client. No "I", "me" or "my", even in a quote.
- Use the pronouns from the form. When the pronouns answer is blank, use the person's first name and "they", never a guessed "he" or "she".
- Refer to them by `display_first_name` after the first full-name mention.
- Short sentences. No buzzwords ("passionate", "guru", "ninja", "rockstar", "synergy", "results-driven"). No exclamation marks.

## Order of the full bio

1. Who they are at WISE: full name, job title, what they do and who they help (from "What you do at WISE"). Never open with their past.
2. Why clients can trust them: background, years of experience, specialties, credentials. Keep at most two concrete proof points, preferring ones with numbers.
3. One human line: what they enjoy about the work, life outside work or the fun fact. One or two details, not a list of hobbies.

## Facts

- Use only what the form says. Tidy grammar, capitalisation and abbreviations ("6 yrs" becomes "six years"; "wordpress" becomes "WordPress"), but never add an employer, number, school, award or claim that is not in the answers.
- Write numbers as digits only when the digits appear in the answers; `check_bio.py` fails a number the form does not contain. "about 6 yrs" can become "about six years" or "6 years".
- Leave out the work email, start date and LinkedIn URL. They are for the web team, not the bio text.
- Leave out the location. It is for the web team's records, not the bio text.

## Do-not-include

Read "Anything we should NOT include" first. Turn it into concrete terms and pass each one to `check_bio.py --exclude`: the words the person named and the specific answers they point to. "Don't mention my kids or where I live" gives `--exclude kids --exclude children --exclude <their city> --exclude <their state>`, plus any activity tied to the kids, such as `--exclude hockey`. Then leave those details out of every section.

## Short bio

One sentence that works alone on a team card: name, title, and the one thing clients come to them for. A second sentence only if it adds a proof point.
