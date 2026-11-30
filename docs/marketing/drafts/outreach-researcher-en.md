# Message to a researcher (EN)

Status: draft. Phase: **MVP**. Addressee example: Éva Székely (KTH), see plan §4.2.
Route: the contact on her public KTH profile page. Adapt the second paragraph for Jürgen
Trouvain (pauses in read speech) or Gerrit Kentner (implicit prosody). ≈ 900 characters.

---

Subject: Breath groups as feedback for writers

Dear Dr Székely,

I'm a software developer. I'm building airlint, an open-source linter for prose that models
breathing. It estimates where a reader of a Russian text would need to inhale. It flags phrases
that run past one comfortable breath, and stretches where every breath group has the same length.

Your ICASSP 2020 paper on breathing in spontaneous speech synthesis helped us size the "air
tank". It gives 7.9 s as the 95th percentile of breath-group duration. Wang et al. (2010) give
a mean of about 4 s for read speech. From the two we set a 6 s default.
Our notes: [link to literature.md].

One question, if you have a minute. The 7.9 s figure comes from spontaneous speech. Would you
expect read prose to differ?

The code is MIT-licensed: [REPO]. No reply needed if you're busy.

Best regards,
Mikhail Podgurskiy
