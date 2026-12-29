# Erzeugt content.json – die Ideenbank für die automatischen Posts.
import json, itertools
TAGS=["#2027goals #slowliving #intentionalliving #tinyhabits #softlife #newchapter",
      "#2027bingo #bucketlist #2027goals #slowliving #thatgirl #goalsetting",
      "#tinyhabits #dailyrituals #slowmornings #intentionalliving #habittracker #2027goals",
      "#softlife #selfcare #mindfulliving #2027goals #journaling #newchapter"]
END="yearly edit is free on the app store, link in bio."
tips=[
("YOUR\nMORNING","water before your phone. every single day.",["cup","sun","plant","heart","spark"],"start with one glass of water before you open your phone.\nsmall, quiet, and it changes the whole morning."),
("THE 2-MINUTE\nRULE","if it takes two minutes, it counts as a step.",["list","spark","cup","heart","sun"],"make every new habit so small it takes two minutes.\nyou can always do more. you rarely do less."),
("SUNDAY\nRESET","10 minutes: look back, pick your top 3, breathe.",["cal","candle","cup","list","spark"],"ten quiet minutes on sunday.\nwhat felt good? what are your top three for next week?"),
("READ\nMORE","ten pages before bed. that's 12 books a year.",["book","candle","heart","cup","spark"],"ten pages a night adds up to about twelve books a year.\nno pressure. just ten pages."),
("MOVE\nDAILY","a 10 minute walk still counts.",["shoe","runner","sun","heart","spark"],"you don't need a perfect workout.\na ten minute walk after lunch is a real step."),
("SAVE\nSOFTLY","move 5 € to savings every time you skip a coffee to go.",["jar","cup","heart","spark","list"],"saving doesn't have to feel strict.\ntiny, regular, automatic. it adds up."),
("PHONE\nDOWN","no screens for the first 20 minutes of your day.",["phone","sun","cup","plant","spark"],"give the first twenty minutes of your day to yourself.\nyour phone can wait."),
("ONE LINE\nA DAY","write one sentence about today. that's it.",["letter","candle","book","heart","spark"],"a journal doesn't need pages.\none line a day, and by december you have your whole year."),
("CALL\nSOMEONE","one call a week to someone you love.",["phone","heart","letter","cup","spark"],"friendship is a habit too.\none call a week, no reason needed."),
("COOK\nAT HOME","one home-cooked meal a day. simple is enough.",["pot","plant","heart","cup","spark"],"it doesn't have to be fancy.\none simple home-cooked meal a day is a gift to your body."),
("SLEEP\nFIRST","same bedtime, five nights a week.",["candle","heart","book","sun","spark"],"most goals get easier after a good night.\npick a bedtime and protect it."),
("STRETCH\nIT OUT","five minutes of stretching after you wake up.",["runner","sun","plant","heart","spark"],"five minutes. on the floor. before coffee.\nyour body will thank you by february."),
("TIDY\nTEN","ten minutes of tidying every evening.",["house","candle","plant","heart","spark"],"set a timer for ten minutes and tidy one corner.\nwaking up to a calm space feels like a fresh start."),
("GET\nOUTSIDE","fresh air before noon, every day.",["sun","mountain","shoe","plant","spark"],"a few minutes outside before noon.\nlight, air, a little movement. that's the whole step."),
("LEARN\nSOMETHING","15 minutes on one skill, three times a week.",["book","list","cup","spark","heart"],"fifteen minutes, three times a week.\nby summer that's a new skill."),
("PLAN\nTOMORROW","pick tomorrow's one most important thing tonight.",["list","candle","cal","heart","spark"],"before bed, write down the one thing that matters most tomorrow.\nthe morning starts easier."),
("DRINK\nWATER","a full bottle on your desk. refill twice.",["cup","plant","sun","heart","spark"],"keep a bottle where you can see it.\nrefill it twice. done."),
("SAY\nNO","one kind no this week to protect your time.",["heart","candle","list","cup","spark"],"every no to something small is a yes to your own plans.\nkind, short, no long explanation."),
("CREATE\nSOMETHING","20 minutes for a hobby that's just for you.",["yarn","camera","vase","music","spark"],"twenty minutes for something you love, not something you have to do.\nknit, draw, play, write."),
("MONTHLY\nREVIEW","last day of the month: what felt good?",["cal","list","candle","heart","spark"],"once a month, look back.\nwhat felt good? what can go? what's next?"),
]
quotes=[("SLOW IS\nSTILL\nPROGRESS.","note to self:",["candle","spark","heart"]),
("TINY STEPS,\nEVERY DAY.","my 2027 resolution:",["shoe","spark","heart"]),
("YOU DON'T\nHAVE TO DO\nIT ALL TODAY.","gentle reminder:",["cup","spark","heart"]),
("START\nBEFORE\nYOU'RE READY.","note to self:",["plane","spark","heart"]),
("A MISSED DAY\nIS JUST AN\nEMPTY DOT.","for the hard days:",["candle","spark","heart"]),
("SOFT LIFE,\nSTRONG\nHABITS.","2027 mood:",["plant","spark","heart"]),
("KEEP THE\nPROMISES YOU\nMAKE TO YOU.","note to self:",["letter","spark","heart"]),
("GOOD THINGS\nGROW\nSLOWLY.","remember:",["plant","spark","heart"]),
("DONE IS\nBETTER THAN\nPERFECT.","note to self:",["list","spark","heart"]),
("THIS YEAR,\nI CHOOSE\nCALM.","2027 mood:",["candle","spark","heart"]),
("ONE STEP\nIS ENOUGH\nFOR TODAY.","gentle reminder:",["shoe","spark","heart"]),
("REST IS\nPART OF\nTHE PLAN.","for the hard days:",["candle","spark","heart"]),
("BECOME HER,\nQUIETLY.","2027 mood:",["heart","spark","sun"]),
("I DON'T NEED\nA NEW ME.\nJUST A KIND ONE.","note to self:",["heart","spark","plant"]),
("THE YEAR IS\nLONG. BE\nPATIENT.","remember:",["cal","spark","heart"])]
bingo=[("go surfing","wave"),("take a solo trip","plane"),("read 12 books","book"),("run a 10k","runner"),("knit a sweater","yarn"),
("go to a concert","music"),("see a sunrise hike","mountain"),("plan a girls trip","cheers"),("try pottery","vase"),("write a letter by hand","letter"),
("a photo a day","camera"),("grow something","plant"),("cook 5 new dishes","pot"),("build an emergency fund","jar"),("start a new job","cal"),
("one day fully offline","phone"),("make a new close friend","heart"),("a slow beach day","sun"),("a café date with yourself","cup"),("30 days of journaling","list"),
("say yes to something new","dice"),("find a home you love","house"),("light candles on a tuesday","candle")]
toc=[("YOUR 2027",["sun","morning walk"],["candle","evening walk"]),("SUNDAY",["book","reading day"],["cheers","friends day"]),
("TRAVEL",["plane","solo trip"],["cheers","girls trip"]),("MORNINGS",["cup","coffee"],["plant","matcha"]),
("JOURNAL",["letter","one line a day"],["book","long pages"]),("WEEKEND",["mountain","hike"],["house","cosy at home"]),
("HOBBY",["yarn","knitting"],["vase","pottery"]),("SPORT",["runner","run"],["shoe","pilates"]),
("MONEY",["jar","save first"],["list","budget plan"]),("BINGO",["dice","surprise me"],["list","plan it all"])]
lists=[("5 TINY HABITS\nFOR JANUARY",[("cup","water before your phone"),("book","ten pages a night"),("shoe","a 10 minute walk"),("letter","one line in your journal"),("candle","same bedtime, most nights")]),
("YOUR SUNDAY\nRESET",[("list","look back at your week"),("cal","pick your top 3"),("house","tidy one corner"),("pot","plan simple meals"),("candle","early night")]),
("BINGO IDEAS\nFOR ANY BUDGET",[("sun","a slow beach day"),("letter","write a letter by hand"),("mountain","a sunrise hike"),("plant","grow something"),("camera","a photo a day")]),
("SLOW\nMORNINGS",[("sun","open the curtains first"),("cup","coffee without your phone"),("runner","five minutes of stretching"),("letter","one line of intention")]),
("SELF-CARE THAT\nCOSTS NOTHING",[("shoe","a long walk"),("book","library books"),("phone","an evening offline"),("heart","calling your best friend"),("candle","an early night")]),
("WINTER\nRITUALS",[("candle","candles at dinner"),("book","a book and a blanket"),("pot","a big pot of soup"),("yarn","a slow knitting project")]),
("MONEY HABITS,\nSOFTLY",[("jar","save on payday first"),("list","note your spending weekly"),("cup","one café treat a week"),("cal","a monthly money date")]),
("FRIENDSHIP\nGOALS",[("phone","one call a week"),("cheers","a monthly dinner"),("letter","a handwritten card"),("plane","one trip together")])]
features=[("ONE CALM\nLIST","your rituals and weekly steps for today, in one place","today",["cup","heart"]),
("YOUR YEAR\nAS BINGO","24 squares for 2027. five in a row is bingo","bingo",["dice","heart"]),
("ONE DOT\nA DAY","twelve weeks of tiny habits, one dot at a time","rhythm",["candle","heart"]),
("BIG GOALS,\nSMALL STEPS","every goal gets daily and weekly steps","goals",["list","heart"]),
("KEEP ONE\nMOMENT","one line and one photo a day","journal",["camera","heart"])]
posts=[]
for t,h,i,c in tips: posts.append(dict(type="tip",kicker="tiny step",title=t,hand=h,icons=i,caption=c))
for t,pre,i in quotes: posts.append(dict(type="quote",text=t,pre=pre,icons=i,caption=t.lower().replace("\n"," ")))
for item,ico in bingo: posts.append(dict(type="bingo",item=item,icon=ico,caption=f"add to your 2027 bingo: {item}.\n\nwhich square is next on yours?"))
for title,a,b in toc: posts.append(dict(type="thisorthat",title=title,a=a,b=b,caption=f"{title.lower()}: {a[1]} or {b[1]}?\n\ntell us in the comments."))
for title,items in lists: posts.append(dict(type="list",title=title,items=items,caption=title.lower().replace("\n"," ")+".\n\n"+"\n".join(x[1]+"." for x in items)+"\n\nsave this for later."))
for title,hand,scr,i in features: posts.append(dict(type="feature",title=title,hand=hand,screen=scr,icons=i,caption=title.lower().replace("\n"," ")+".\n\n"+hand+"."))
# mischen: morgens tip/quote, mittags bingo/this-or-that, abends list/feature/quote
by={k:[p for p in posts if p["type"]==k] for k in ["tip","quote","bingo","thisorthat","list","feature"]}
order=[]; i=0
while any(by.values()):
    for pool in (["tip","quote"][i%2:]+["tip","quote"][:i%2], ["bingo","thisorthat"] if i%3 else ["thisorthat","bingo"], ["list","feature","quote"][i%3:]+["list","feature","quote"][:i%3]):
        for k in pool:
            if by[k]: order.append(by[k].pop(0)); break
    i+=1
for n,p in enumerate(order):
    p["caption"]=p["caption"].strip()+"\n\n"+END+"\n\n.\n"+TAGS[n%len(TAGS)]
json.dump(order,open("content.json","w"),ensure_ascii=False,indent=1)
print(len(order),"posts")
