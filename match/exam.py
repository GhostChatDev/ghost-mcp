# Writes exam.json. Each row: skill(s) that are right | a request to tune with (dev) | a request never tuned against (held).
import json
rows = """
app-idea-to-plan|i have an idea for an app, help me shape a first version|my app idea is too big, what do i build first
choose-the-stack|which tools should i use to build a shop website|react or something else for my booking app
project-setup|set up a new tidy web project|create the folders and the one command to run my new site
screens-and-flows|list all the screens my app needs before building|what should each page show when there is no data
database-design|design the database tables for a booking app|what tables do i need for customers and orders
database-migrations|add a column to my live database without losing data|rename a table while the app is running
queries-and-indexes|my database query is very slow|paging through thousands of rows from the database
row-rules-and-supabase|users can see other peoples rows in supabase|turn on row level security
api-design|design the api endpoints and error answers|what should my server routes return
file-uploads-and-storage|upload pictures safely|let people upload their profile photo
jobs-webhooks-and-emails|send a welcome email later in a queue|stripe sends the same webhook twice
server-with-node|make a small node server|write a backend that takes a form request and answers
payments-with-stripe|take payments with stripe|add a monthly subscription with a free trial
roles-and-teams|only admins should delete things|invite team members with different permissions
secrets-and-keys|where do i put my api key safely|i committed a password to github
sign-in-and-sessions|add login and password reset to my app|let users sign in with google and stay signed in
dashboards-and-tables|build an admin dashboard with a searchable table|show my sales numbers on an overview page
fast-pages|my website is slow|make the site load quickly on a cheap phone
forms-that-work|people do not finish my sign up form|build a contact form that works by keyboard
landing-page-that-sells|make a landing page that sells|write the headline and pricing section for my product page
backups-and-restore|backup my database|how do i restore the data if it gets deleted
deploy-and-go-back|deploy my app and roll back|put my site online safely
errors-and-logs|i do not know when my app crashes|add logging so i can see who got an error
tests-that-matter|write tests for my app|which five tests should i write first
ai-features-in-apps|add an ai chat to my app|let users ask questions about their own documents
app-for-android-and-iphone|put my website in the app store|turn my web app into an iphone and android app
installable-app-and-offline|make my website work offline|add to home screen as a pwa
search-and-sharing|my site does not show up on google|links to my page look ugly when shared in chat
debug-live-apps,diagnosing-bugs|my live site is broken and customers complain|production is down, help
motion-kit,motion-for-apps-and-sites|add a press animation and a sheet that slides up|make the buttons and lists in my app move nicely
quality-ten-of-ten|make my app excellent, give it marks and fix the weakest|my website works but feels mediocre
remotion-videos|make a video with remotion and react|one personalised video per customer from react code
break-ui|try to break my ui with very long names|what happens with empty and huge data in this card
code-review|review my changes before merging|check this branch against our standards
diagnosing-bugs,debug-live-apps|find the cause of this hard bug|it got much slower since last week and i cannot see why
frontend-design|my page looks like every ai template, give it a real design|choose fonts and colours that are not generic for my web app
mobile-native|my web app feels like a website in a browser on phones|the page zooms and bounces on iphone taps
security-best-practices|check my code for security problems|security review of my django app
webapp-testing|test my web app in a real browser with playwright|click through my local site and take screenshots
comics-and-picture-stories|make a comic with speech balloons|a picture book about a fox in six pictures
edit-a-photo|remove the background from my photo|repair an old family photo
find-and-mend-ai-faults|fix the hands in my ai picture|the letters in my generated image are garbled
one-idea-many-sizes|make this poster in story and banner sizes|resize one design for every social platform
patterns-wallpapers-and-stickers|make a seamless pattern wallpaper|a set of stickers for my chat
picture-looks|give my picture a lino print look|which art styles can my image have
picture-prompts|write a prompt for an image generator|i want a photo of a cosy cafe, what do i type
product-photos|photos of my candles to sell online|take a picture of my product on white
same-character-every-time|keep my hero looking the same in every image|my character changes face between pictures
thumbnails-posters-and-covers|make a youtube thumbnail|design a book cover people can read when small
ads-and-product-videos|a 15 second advert for my bakery|short commercial for my small business
edit-phone-footage|cut my phone clips into one video|join and straighten the videos from my holiday
film-look-and-colour|colour grade my video|the skin looks green in my clips
music-video-and-beat-cuts|make a music video cut on the beat|time the pictures to my song
picture-to-video|make my still picture move|join two clips without a jump
short-video-people-finish|plan a tiktok people watch to the end|a 30 second vertical video idea
storyboard-and-shots|storyboard for a video|plan the shots before i pay for any clip
video-shot-prompts|write the prompt for one video clip|the camera movement in my ai video is wrong
logo-motion-and-loops|animate my logo|make a looping gif sticker
motion-basics|my animation slides like cardboard|how long should a transition take and what eases first
threejs-film-scene|a small 3d intro scene for my web page|a product on a table with a slow camera in three.js
titles-and-text-motion|moving titles for my video|animated name lines and words on screen
charts-and-maps-that-move|a bar chart race video|an animated map showing our growth
coding-lesson-video|a video that teaches javascript by typing code|highlight the important line in a coding tutorial video
explainer-script|write the script for a short explainer|what should the narrator say to explain interest rates
explainer-video-by-code|make an explainer video with only code|drawn shapes and captions that explain my idea as a video
music-and-song-prompts|write a prompt for a song|lyrics and style for an ai music generator
one-look-for-a-whole-project|keep one visual style across all my pictures and videos|a style card for my whole brand project
podcast-and-audio-stories|turn this article into a podcast episode|an audio story for kids from my text
talking-person-videos|a video where a presenter talks to camera|make an ai avatar speak my message
voice-over-and-captions|captions for my short video|write narration that sounds like a person
app-website-and-game-ideas,idea-finder|give me fresh ideas for a small app|i want to build something but have no idea what website
idea-finder|ten different ideas for a birthday party|gift ideas that are not all alike
plan-anything|plan our move to a new house|a schedule for learning spanish with what can go wrong
words-that-work|write a hard email to a client|a product description that does not sound like a robot
cv-and-letters|write my cv|cover letter for a job application
invoices-forms-and-lists|make a pdf invoice|a booking form and price list to print
long-files-to-short|summarise this 80 page pdf|condense a long chat into the main points with page numbers
look-it-up-and-check|check whether this claim is true|verify these dates and sums before i publish
pdf-files|merge two pdf files|fill in this pdf form and make it smaller
slides|make a powerpoint deck|a presentation for my team meeting
spreadsheets|excel sheet with formulas|clean up this messy csv table
word-files|make a word document with a table of contents|edit my docx and add page numbers
scene-director|direct a cinematic game intro in three.js|plan a title sequence with shots for my webgl reveal
feature-investigator,target-router|work out how this feature of my own software works|investigate how this program saves files
game-sounds|make a sword swing sound effect from code|i need coin and jump sounds for my game
mixing-and-loudness|make my sounds the same loudness|the music drowns the voice
robot-and-monster-voices|robot voice from code|a monster growl without an actor
weather-and-places|rain background sound loop|forest ambience with birds generated by code
music-from-code|generate background music for my game with code|a free battle music loop without any licence
pictures-from-code|draw an app icon with code|generate a simple svg landscape background
video-from-code|render a short title intro mp4 without any ai model|a moving bar chart mp4 from numbers with ffmpeg
ghost-sketch-to-mesh|make a 3d model of a barrel|turn my sketch into a 3d asset
ghost-game-ready|is this glb model ready for my game|check triangle count and size of my model before use
ghost-godot-drop|import this glb into godot|hand my 3d model to the godot project
ghost-credit-gate|how much will this paid 3d generation cost|stop the agent spending credits on model generation
"""
dev, held = [], []
for line in rows.strip().splitlines():
    right, a, b = line.split("|")
    dev.append([a, right.split(",")]); held.append([b, right.split(",")])
json.dump({"dev": dev, "held": held}, open(__file__.replace("exam.py", "exam.json"), "w"), indent=0)
print(len(dev), "dev,", len(held), "held")
