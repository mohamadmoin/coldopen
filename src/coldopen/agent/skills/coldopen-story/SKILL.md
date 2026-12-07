---
name: coldopen-story
description: Editorial thinking for a cold open or teaser cut from a long talk video. Covers deciding what the piece is, reading the transcript for material, building a story around one open question, and offering concepts for the owner to choose. Use before any edit list is written, and again when the owner rejects a cut for its story or message.
---

# coldopen-story: find the story before you cut

This stage decides whether the result is good. Picture, voice and music cannot rescue a piece that has no story.
The work is reading, choosing and asking. Nothing is built until the owner has chosen a concept. You work from two
files made by the transcript stage:

- `work/transcript.txt`: one line per stretch of speech, as `[41:07.30-41:15.90] S2: the words`. Times are
  minutes and seconds in the source. Minutes keep counting past 59, so `73:12.40` is 1 h 13 min 12 s.
- `work/words.json`: every word as `{w, s, e, spk}` with start and end in milliseconds. Use it to measure how long
  a line really takes and where the pauses are.

You cannot hear the audio or watch the video. You read text. A line that looks strong on paper may be mumbled,
said as a joke, or spoken over by the other person. Mark such doubts and ask the owner.

Other stages have their own skills. Do not redo them here: `coldopen-director` (the whole job and when to ask the
owner), `coldopen-source` (ingest, transcript), `coldopen-edit` (edit list and cut points), `coldopen-picture`,
`coldopen-voice`, `coldopen-music`, `coldopen-verify`.

## 1. Establish what the piece is

People say "teaser" for two different things. Ask the owner which one they mean before reading for material.
In one job this was found out only after several rounds, and it changed the ending.

The questions in this section apply if not already answered in the director's opening questions (kept in `brief.md`).
Read `brief.md` first; do not ask the owner twice.

| | Opening highlight (cold open) | Teaser |
|---|---|---|
| Where it plays | At the start of the episode itself | Somewhere else: a feed, a story, a message |
| Its job | Keep the viewer watching the episode | Bring people to the episode |
| The viewer | Has already pressed play | Is scrolling past, often with the sound off |
| How it ends | Hands over to the episode. At most the episode title. No "watch the full episode" card: they are watching it | The loop stays open, then where to watch |
| Shape | Usually the episode's shape (often 16:9) | Often vertical, designed for that frame |

The owner may want both. Then they are two cuts with two endings, and often two stories. Also ask now:

1. Who publishes it, and where? This sets the last card.
2. Is the owner one of the people on screen? If yes, read "Modesty" below before anything else.
3. What is the episode's title? An opening highlight should confirm the title's promise in its first seconds.
4. Is there a passage that must be in, or one that must stay out? These are hard constraints (see "Ethics").
5. How long should it be?

### Typical lengths

The defaults are 45 to 90 s for an opening highlight and 30 to 60 s for a teaser. Where they come from:

- Opening highlight: video podcasts in the conversational style run about 45 to 90 s. The Diary of a CEO lists
  "00:00 Cold open, 00:55 Guest intro" in its chapters. Guides for audio-only shows say 10 to 30 s (vendor blogs:
  Resound, Goldcast). An owner may ask for up to two minutes; then the story must earn it.
- Teaser for a feed: shorter, often 30 to 60 s. This is a starting point; platforms and audiences differ.

Length is the owner's decision. Give your recommendation with a reason.

## 2. What the piece has to do

In order of importance. When two of them pull against each other, the higher one wins.

1. **Earn the first seconds.** Open on the strongest line, in the middle of a sentence if that is where it starts
   to matter. No logo, greeting or title first. (Vendor blogs agree on this: lenspov, air.io, Alan Spicer,
   Joyspace.)
2. **Raise one question and leave it open.** A teaser is a promise. A summary is the opposite: if the piece
   answers its own question, nobody needs the episode.
3. **Show why it matters.** Stakes: what is lost, what it cost, who is affected.
4. **Let something change.** Even in a minute the viewer should feel a small arc: tension, a turn, a new question.
5. **Be understood with the sound off.** This matters most for a teaser in a feed. Lines with a concrete number
   or a short plain claim survive as captions. Long winding sentences do not.
6. **End in the right way for its kind.** Hand over (opening highlight) or say where to watch (teaser).

One rule stands above the list: stay true to what the speakers meant. A sentence out of context can win attention
and cost trust.

## 3. Read the transcript

Read all of it. The story is built from across the conversation, so the whole of it must be in view.

1. **Find out who is who.** Speakers appear as `S1`, `S2`. The one who asks most questions is usually the host.
   Confirm with the owner. The numbers come from a recogniser and can be wrong where people talk over each other.
   A transcript from local Whisper has no speaker labels (`-`): work out who speaks each chosen line from the text
   (who asks, who answers), and mark doubtful lines in the concept page for the owner to confirm.
2. **Draw a segment map.** List the topics in order, each with start, end and a mark for strength. Example:

   ```
   00:00-06:30   greetings, how they met                weak
   06:30-19:10   why the first restaurant failed        strong: numbers, an admission
   19:10-31:00   hiring and staff                       medium: one good story
   ```

3. **Mark candidates (a selects list).** Aim for 12 to 20. For each, write the time, who speaks, the words, and
   one line on what it is good for. Look for:
   - **Hooks**: a line that makes a stranger stop. Surprising, plain, short.
   - **Reversals**: "I used to think X. I was wrong."
   - **Questions left open**: mostly the host's. A good question is worth more than a good answer here.
   - **Stakes**: money, time, health, a decision that cannot be undone.
   - **Concrete numbers**: they read at a glance and can fill the frame for a moment.
   - **Admissions**: "I don't know", "I was afraid", "we got it wrong". Short honest answers are rare and strong.
   - **Humour**: a laugh makes the talk feel real. You cannot hear whether it lands. Ask.
   - **The strongest single sentence** of the whole talk. Know which one it is, even if you do not use it.
4. **Note what each candidate needs.** Does it use "it", "that" or "they" for something said earlier? Does it
   answer a question the viewer has not heard? Does it use a term explained ten minutes before? Write down what
   would supply the context: the host's question, an earlier line, a few words on a card. If nothing short can,
   the line is not a candidate.
5. **Note what you cannot judge.** Irony, a joke, a hesitant delivery, a line swallowed by a laugh, a name or
   number the recogniser may have misheard. Mark it "check with owner".
6. **Measure the long ones.** For any candidate over about 10 s, get the true spoken length from `words.json`.

A selects entry looks like this:

```
41:07.30-41:15.90  S2 (guest)  "We lost forty thousand in the first year, and I still thought it was working."
  good for:  stakes; a number; an admission
  needs:     nothing, it stands alone
  check:     said with a laugh? If so it may play lighter than it reads.
```

Keep the map and the selects in a plain file in the project, so later rounds start from them. Word times can be
off by a few tenths of a second: choose lines by their words here; exact cut points belong to `coldopen-edit`.

## 4. Build a story, not a list

A list is "a good clip, then another good clip". A story is one thought that moves. Anthony Smith, who made the
trailers for The Diary of a CEO, describes the work as thinking like a documentary maker, starting from how the
show should make people feel, and building bridges between clips (interview in Inside Audio Marketing).

1. **Write the spine in one sentence.** The spine is usually a question the piece raises and does not fully
   answer. Take it from the audience, not from the guest's biography: what would a stranger want to know?
   Example: "Would she open the restaurant again, knowing what it cost?"
2. **Choose the opening line.** The strongest line that also points at the spine. Often it is the host's
   question, or the middle of an answer.
3. **Choose the stakes.** One or two lines that say why the question matters.
4. **Choose the turn.** Something that changes the viewer's footing: an admission, a reversal, a second question
   under the first.
5. **Choose the ending.** See "How to end" below.
6. **Write the bridges.** For every join, write in a few words why the next clip follows: "because", "but",
   "which means", "so what did you do?". A bridge can be the host's question, a shared word, cause and effect, a
   contrast, or a few words on a card. If you cannot write the bridge, the two clips do not join. Find another
   clip or drop one.
7. **Order for the story, not for the episode.** The order will often differ from the order spoken. That is
   normal, within the limits in "Ethics".
8. **Read the beat list as text.** Does it read as one thought? Could the beats be shuffled with no loss? If
   they could, it is still a list.
9. **Cut.** Leave out anything that answers the spine's question, anything that needs more context than it
   gives back, a second example of the same point, and good lines that belong to a different story. Keep those
   for another concept.
10. **Add up the length** from the spoken lengths, plus pauses and cards. See "Estimating length".

### Questions without answers

Play a question and cut before the reply, or on the first word of the reply. An open loop is the reason to keep
watching. Use it for the ending and perhaps once more. A piece made only of unanswered questions gives the viewer
nothing to hold.

### Silence

Mark in the beat list where a pause does the work: after a short hard line, so it can land; before a long
passage, so the viewer settles. Mark also where the piece should be without music. Descript's guidance on scoring
speech is to keep music out from under the pivotal revelation. You say where and why. How long the pause is, and
what the music does around it, belong to `coldopen-edit` and `coldopen-music`. Trailer editors choose the music
before they lock the cut and place story events on musical events (Derek Lieu). "Have the music before you lock the
edit" means: before pause lengths are final and before the full render. In and out points are exact from the first
draft; what is provisional in the first draft is the length of the pauses between phrases. So fix the order of beats
here and expect the pause lengths to move later.

### How to end

- **Opening highlight:** end on a new question, cut before its answer. Then hand over to the episode. The
  episode's title may appear. Nothing asks the viewer to go and watch something.
- **Teaser:** the last spoken line leaves the loop open. Then a card says where to watch. Who publishes decides
  what the card says.
- Do not end on the answer, on a summary line, or on thanks.

### Estimating length

Count each line as spoken. Tightening pauses saves less than it seems. In one job, shortening pauses alone took
about a tenth off a long passage. Removing fillers and held sounds as well took about a quarter. Do not promise a
length that depends on more than that. If the piece is too long, remove a beat. Do not squeeze every beat.

## 5. Shapes a piece can take

Offer concepts in different shapes, so the owner compares real alternatives and not three versions of one.

| Shape | What it is | Fits when | Watch for |
|---|---|---|---|
| Open question | A question, a short honest reply, stakes, a deeper question, one longer passage, a new question cut before its answer | The talk circles one hard question. This is the safe default | The longer passage answering everything |
| Cliffhanger and thesis | A shock, raised stakes, then the speaker's main idea | The idea is strong and can be shown in part | Playing the thesis whole: then the piece has answered itself |
| Character portrait | Who this person is and what a choice cost them | The guest's own story is the episode | Wrong when the owner is the person on screen (see "Modesty") |
| Question montage | Many questions, almost no answers | A wide-ranging talk with a sharp host | No arc; it reads as a list unless the questions build |
| Single idea | One thought, complete, short | A teaser for a vertical feed, where a full small thought travels well | It can satisfy. The thought must make people want more like it |

Not offered as defaults. Say so on the concept page, with the reason, so the owner knows they were considered:

- **Highlight reel** (the best bits in order): it summarises, so nobody needs the episode.
- **Narrated trailer** (a voice-over explains): it needs a new recording and loses the feel of a real talk.
- **Stock or generated cutaways**: they weaken the feeling that this conversation happened.

## 6. Modesty: when the owner is the person on screen

If the owner publishes a piece in which they speak, it must not read as self-promotion. An owner who is shown a
cut that flatters them will usually find it embarrassing. The piece should be about the question or the idea.

- No name strap, no job title, no honorific on screen. Cards carry the topic and the show.
- Let the other speaker's question lead. The owner then appears as someone answering, not announcing.
- Leave out lines where they are praised, or where they list what they have done.
- Prefer their doubts and admissions to their conclusions.
- The character portrait shape is usually wrong here.
- If their name must appear somewhere, ask exactly how it should read.

## 7. Ethics of cutting speech

1. **Do not change what someone meant.** Test each beat: would the speaker, watching it, say "yes, that is what
   I meant"? If you are not sure, it fails.
2. **Never build a sentence from words of different sentences.**
3. **Joining two sentences** is acceptable only if the joined meaning is one the speaker expressed in this
   conversation. Do not pair a question with the answer to a different question.
4. **Qualifiers stay.** Removing fillers, false starts and pauses is fine. Removing "probably", "in some cases" or
   "not yet" is not.
5. **A word removed from inside a sentence** is a change only the person who said it may ask for. Record it.
6. **Jokes and irony.** A line said as a joke can read as a sincere claim once cut out. You cannot hear it. Ask.
7. **A question cut before its answer** must not suggest an answer the speaker did not give.
8. **Owner constraints are hard.** If the owner names a passage that must be in, or one that must stay out, state
   it back to them: the words, the times, its length as spoken, and how much of it each concept uses. Do not
   shorten or drop a mandatory passage without asking.
9. **Other people.** If a line names a third party or is a personal admission, ask the owner before using it.

A mandatory passage needs a role in the story; simply placing it in is a common failure (section 9). Ask what it
does for the spine. If it answers the question, let the passage be a step and raise a new question after it.

## 8. The concept stage

1. Build two to four concepts, in different shapes, each on one page (template below). Write the concept pages to
   `concepts.md` in the project folder and show them in the conversation.
2. Compare them in one small table: strength of the opening, arc, risk of misreading a speaker, how much it
   depends on things you cannot judge, work to build.
3. Recommend one and say why in two or three sentences.
4. List the shapes you did not offer and why.
5. Put the owner's decisions in one list, each with options and your recommendation.
6. Run the checklist below.
7. Show the owner. Then **stop and wait for their choice.** Build nothing before it: no edit list, no render.

If stills from the source are already available (see `coldopen-picture`), put one beside each beat. Real frames
make a concept easier to judge than words alone.

Approval of a written concept is not approval of taste. In one job the owner approved the concept and the plan,
then rejected the finished first version on every front. So once a concept is chosen, show something cheap next: a
rough cut of the speech, or stills, and ask "Does this feel right?" The draft the owner sees first has speech and
captions, no music. Music is agreed after that draft unless the owner already has a track, in which case read the
track before fixing pause lengths (`coldopen-music`). `coldopen-director` covers the order of reviews.

### Concept page template

```markdown
# Concept B: <title, a few words>

Kind: opening highlight | teaser        Shape: <from section 5>        Length: about <n> s

## Pitch
<One paragraph. The question the piece raises, how it moves, how it ends, how the viewer should feel.>

## Spine
<The question, in one sentence, in the viewer's words.>

## Beats
| # | Time in source | Who | Line (quoted from the transcript) | Job | Bridge to the next | Spoken length |
|---|---|---|---|---|---|---|
| 1 | 12:40.10-12:44.80 | host | "If you were starting today, would you open it at all?" | hook, raises the spine | her short reply | 4.7 s |
| 2 | 12:45.60-12:47.00 | guest | "I'm not sure I would." | admission | silence, then what it cost | 1.4 s |
| 3 | ... | | | | | |

Ending: <the last line, where it is cut, and what follows: hand-over or where-to-watch card>

## What it asks of picture and sound
<Pauses or silence and why. Places with no music. Numbers or words that should fill the frame. Cards and their
text. Anything that depends on a second speaker being visible.>

## Owner's constraints
<Mandatory passage: how much is used, in which beats. Forbidden material: confirmed absent.>

## Strengths
- ...

## Risks
- <Including every line marked "check with owner", with its time.>
```

### Checklist before showing concepts

- [ ] The owner has said whether this is an opening highlight or a teaser, and each concept ends accordingly.
- [ ] Each concept has a spine written as one question, and the piece does not fully answer it.
- [ ] Every quoted line is copied from the transcript with its time. Nothing is paraphrased inside quote marks.
- [ ] Every join has a bridge written down.
- [ ] No beat needs context that the piece does not supply.
- [ ] No sentence is built from parts of different sentences. Every join passes the "that is what I meant" test.
- [ ] Mandatory and forbidden passages are stated back, with times and lengths.
- [ ] Lengths are added up from spoken lengths, not guessed.
- [ ] If the owner is on screen: no name strap, no titles, the other speaker's question leads.
- [ ] No decoration drawn from the topic's first obvious symbol.
- [ ] Lines whose tone you cannot judge are listed for the owner with their times.
- [ ] The concepts differ in shape. One is recommended. The rejected shapes are named with reasons.

## 9. Why a first version failed, and how the second differed

These are lessons from one job, put generally.

- **Themed decoration is not an idea.** The first version drew a symbol taken from the topic and animated it
  through the piece. The owner found it superficial and asked for the thinking of a film director. The second
  version had no motif: only people, words and numbers. Do not reach for the first symbol the topic suggests.
- **A hook plus a passage is not a story.** The first version was one hook and then the owner's requested
  passage, played whole. It answered its own question and gave no reason to watch the episode. The second was
  drawn from the whole conversation: the host's question, a short honest reply, the stakes, a deeper question,
  the passage as one step, then a new question cut before its answer.
- **The piece was about the person.** A name strap and a title about the speaker read as self-centred when the
  speaker was also the publisher.
- **A planned rough-cut review was skipped.** Picture and sound were built in one pass on an approved plan.
- **After a rejection, fix the craft.** Do not jump to the opposite style. Each swing keeps the real fault.
- **Do not offer these as defaults:** a drawn motif from the topic, bars that open, a grade that shifts with the
  mood, a name strap, a synthesised score, designed sound effects. All were rejected together.

## Pitfalls

| What goes wrong | How to notice | What to do |
|---|---|---|
| The piece answers its own question | After reading the beats you know the answer | End earlier, or raise a new question after the answer and cut there |
| A clip list | Beats can be shuffled with no loss; bridges cannot be written | Go back to the spine. Drop clips that do not serve it |
| A line needs context | It has "it" or "that" with nothing to point at; a stranger would ask "what?" | Add the question that prompted it, or drop the line |
| The story follows the guest, not the audience | The spine is a statement about the person | Rewrite the spine as a question a stranger would ask |
| A mandatory passage is simply placed in | One beat is far longer than the rest and nothing follows it | Give it a role. Ask the owner whether part of it may be used |
| "Teaser" was never defined | You are writing a where-to-watch card for a piece that opens the episode | Ask now. Fix the ending |
| Reading tone from text | A candidate depends on being sincere, or funny | Mark it. Ask the owner to listen at that time |
| Too many ideas | More than one question is competing | One spine per concept. Move the rest to another concept |
| Length promised from tightening | The sum of spoken lengths is well over the target | Remove a beat |
| Flattering the owner | Their name, title or achievements are on screen or in a beat | Remove them. Let the question lead |
| Recogniser errors in a quoted line | A name or number looks odd | Ask the owner to confirm the words |

## Ask or tell the owner

Ask before reading for material, if not already answered in the director's opening questions (kept in `brief.md`):
opening highlight, teaser or both; then the five questions in section 1 (who publishes it, whether the owner is on
screen, the episode's title, what must be in or out, the length). Do not ask the owner twice.

Ask when showing concepts:

- Which concept? Or which parts of which?
- For each line marked "check": please listen at this time. Is it said seriously? Does it land? Is the number
  right?
- May the mandatory passage be shortened or split?
- If a name appears anywhere, how should it read?

Tell the owner, every time:

- What the piece is and how it ends, in one sentence.
- Their constraints, stated back.
- Which concept you recommend and why.
- What you could not judge because you read and do not hear, with times, so they can point at one moment.
- That nothing will be built until they choose.

When a note comes back about one moment, turn it into a rule for the whole piece. If a note questions taste, do
not guess a new style: find what is wrong, research it if needed, and write down what you changed and why.
