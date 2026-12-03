# Final presentation script: slides 7 to 11

Spoken script for slides 7 to 11 of
[`PII_Redaction_Final_Presentation.pptx`](PII_Redaction_Final_Presentation.pptx). Times assume a
relaxed 150 words a minute.

## Slide 7 · Model selection (1:55)

Thanks. Now let's look at what the pipeline produced.

This table lists every model we tried. Two terms will help here. Recall is how much of the
personal information we catch. Precision is how much of what we hide really is personal
information.

E0, at the top, is our baseline. It uses simple pattern rules. They are very precise, but they
only catch about a third of the PII. E1 is a small neural network, and it already catches 78%. For
E2a, we switched to a dilated CNN. This type of network looks at a wider stretch of text, about 30
characters on each side of every character. That gives it more context. For example, when it sees
"my name is" just before a word, it is much more confident that the word is a name. That change
alone added 17 points. E2 is the same network trained on the full dataset, and it reaches 95%.

The highlighted row is our pick. It is the same E2 model, made more cautious. It hides anything it
is even 5% suspicious of, and always hides whole words. Recall goes up to 98.5%, without
retraining. Precision goes down, and we accept that. A miss leaks someone's data, while an extra
redaction only loses some context.

We rejected the last two. E3 is a bigger network. It adds a recurrent layer, so it can use context
from the whole 512-character window, not just 30 characters on each side. But it is 22 times
slower in the browser, for no meaningful gain. E4 ends up where E2 already is, so we kept the
simpler model.

On the test set, used only once at the end, the model still catches 97.9% of the PII.

## Slide 8 · Error analysis (1:40)

Averages can hide problems, so on this slide we break the test results down.

The chart on the left shows the PII types where the model is weakest. Each bar is the share of
that type we catch. Occupation is the hardest, at 83%. Job titles look like ordinary words.
"Teacher" or "manager" is not personal on its own, so the model has to rely on context. Company
names, times and education levels come next, at around 94%. The last bar is the overall average,
98%, for comparison.

The two cards on the right look at slices of the data. The first compares document formats. Forms
and records, like an invoice or a medical file, are harder than free text, probably because there
is less sentence context around each value. The second card is about values the model has never
seen. Almost half of the names, numbers and addresses in the test set never appear in training.
The model still catches 91% of them. So it is not memorising a list of names. It learns what PII
looks like in context.

The two dark boxes at the bottom show real mistakes. On the left, because our threshold is so low,
the model sometimes hides a harmless word like "Hi". That is the price of catching 98% of the PII.
On the right, in French-Canadian messages, the model thinks "Bonjour" is a last name, because it
only learned English. That one comes back in monitoring. But first, let's see how the model
reaches the user.

## Slide 9 · Deployment (1:20)

We train the model with Keras in Python, then export it to TensorFlow.js so it runs in the browser.
The export includes the trained model and its settings file, so the browser prepares the text
exactly like training did.

The dark box on the left is a real output, and it shows our prediction contract. You send in a
piece of text. You get back the redacted text, and every hidden span with its position, its type
and a confidence score. It also says which model version produced it. At the bottom are the errors
for bad input, like an empty message or one over 20,000 characters.

The four cards on the right are our evidence. The first checks that the browser behaves like
Keras. The probabilities match to about one part in a million, and on 44 test messages the browser
and Python give identical redactions. The second card is the container. The server is packaged in
a small Docker image, which our CI builds and tests. The third card is Azure, where the app runs,
with the chatbot key stored as a secret. The last card is latency. Redaction takes 17 milliseconds
on a normal laptop and 181 on a slow one, both under our half-second target.

## Slide 10 · Monitoring (1:30)

Once the model is live, there are no labels in production. We can't check each prediction against
a correct answer. So we watch proxy signals instead. These are measurements that change when the
model starts to struggle.

This chart is a simulated week, using our real model. Each panel is one signal, like the mix of
PII types we find, how much text we hide, how unsure the model is, and speed. The dashed lines are
the alert limits, and the red dots are alerts.

The first four days are normal English traffic, and nothing fires. On days five and six, we send a
lot of French-Canadian prompts. The model was only trained on English, so it starts to struggle. It
finds far more last names than usual, because of words like "Bonjour". It hides more text, and it
is less sure of itself. Those changes cross the limits, so we get drift and over-redaction alerts.

On the last day, we simulate a problem with WebGL, the part of the browser that uses the graphics
card. Without it, the model falls back to the regular processor. Latency jumps from under half a
second to almost five seconds, and the latency alert fires.

Each alert comes with an action, like retraining with French data or switching to a faster
backend. We'll trigger the drift alert live in the demo.

## Slide 11 · CI/CD (1:05)

The last piece is CI/CD, which is how we keep all of this working when the code changes. The slide
reads from left to right.

Every time we push code to a pull request, GitHub runs our linter, which checks code style, and our
fast tests. That takes about a minute.

When a pull request is merged into the main branch, the same checks run again, plus more extensive
ones. They test the model in a real browser and run the parity check between Keras and
TensorFlow.js. Then they build the Docker container, start it, and test it while it runs. All of
this is automatic.

The last step, the release, is manual on purpose. It makes sure only a clean, fully tracked model
can become the champion. It also makes versioning easy to follow, because each release is published
on GitHub with its model version.

At the bottom, we have 180 tests, a locked environment so everyone installs the same versions, and
no secrets in the repository.
