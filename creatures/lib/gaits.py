"""How animals move, as numbers. The engine in rig.py reads these; a creature picks a style with "move": "cat" or changes single numbers.
Joint curves: the angle at each joint over one stride in steps of 10 %, starting when the foot lands. 180 = straight. The first number of a pair is the angle when standing.
Dog walk and trot: medians and curves of Souza et al. 2021, Vet Med 66:8-16. Gallop footfalls: Hudson et al. 2012, J Exp Biol 215:2425. Gallop joints: read by eye from Muybridge's plates (1887), so less exact.
Person walking and running: the usual textbook curves. The other animals are built from these and from how the animal is known to move, not from measurements."""
DOG={
 'walk':dict(duty=.62,elbow=(145,[145,144,146,149,152,150,136,118,122,140]),wrist=(205,[203,207,208,208,206,200,178,104,118,182]),knee=(130,[134,129,127,126,126,124,110,100,108,126]),hock=(132,[129,125,131,137,143,150,138,118,120,130]),blade=(63,[57,61,65,68,70,70,67,63,60,58])),
 'trot':dict(duty=.42,elbow=(145,[150,143,143,147,150,143,122,110,118,137]),wrist=(205,[196,212,216,213,196,138,98,104,160,198]),knee=(130,[139,130,127,126,121,107,90,88,110,134]),hock=(132,[135,117,120,141,153,143,118,100,112,132]),blade=(63,[54,61,68,71,72,71,68,64,60,57])),
 'run':dict(duty=.25,elbow=(145,[150,139,147,150,128,98,80,84,108,138]),wrist=(205,[192,221,206,160,104,78,76,96,142,184]),knee=(130,[126,117,134,152,146,116,82,66,80,108]),hock=(132,[128,113,143,164,158,130,98,84,94,116]),blade=(60,[47,59,71,76,74,68,60,52,46,44]))}
def change(G,**k):
    """a copy with other joint ranges: elbow=1.3 folds the elbow 30 % more while the foot is in the air"""
    O={}
    for g,d in G.items():
        d=dict(d)
        for j,f in k.items():
            r,c=d[j];d[j]=(r,[r+(x-r)*f for x in c])
        O[g]=d
    return O
# Horse: standing and extreme angles from walking and trotting horses (elbow 154 to 109, carpus 185 to 147 walking and 136 trotting, stifle up to 157, hock up to 167; greatest bend at 76 % of the stride in the carpus, 84 % in the elbow): Hodson et al. 2000, Equine Vet J; flat walk and fox trot studies in Comp Exerc Physiol. The lines between them are drawn by hand
HORSE={
 'walk':dict(duty=.62,elbow=(148,[146,148,150,152,154,150,136,118,110,130]),wrist=(180,[178,183,184,185,184,180,162,138,146,170]),knee=(150,[153,149,148,149,151,148,134,118,122,142]),hock=(155,[156,152,154,157,161,163,148,130,130,146]),blade=(60,[56,59,62,65,67,67,65,62,59,57])),
 'trot':dict(duty=.42,elbow=(148,[144,143,147,152,154,140,118,107,112,132]),wrist=(180,[180,185,187,185,176,146,114,108,132,166]),knee=(150,[152,145,146,150,150,132,112,108,122,142]),hock=(155,[156,146,150,160,165,148,122,112,124,144]),blade=(60,[54,59,64,67,68,67,64,61,58,55])),
 'run':dict(duty=.25,elbow=(148,[146,146,152,154,138,112,98,98,114,136]),wrist=(180,[180,187,186,172,130,96,86,98,136,172]),knee=(150,[146,141,150,158,152,126,102,96,108,130]),hock=(155,[152,142,156,168,160,132,106,98,112,136]),blade=(58,[48,56,65,70,69,65,59,53,48,46]))}
HEAVY=change(DOG,elbow=.55,wrist=.72,knee=.45,hock=.35,blade=.6)
CAT=change(DOG,elbow=1.08,wrist=1.05,knee=1.05,hock=.95,blade=1.55)
MAN={'walk':dict(duty=.61,knee=(174,[174,164,163,170,175,168,142,120,140,170]),foot=[(-.32,0),(0,.10),(0,.48),(.42,.88),(.85,1)]),
     'run':dict(duty=.36,knee=(172,[160,140,140,158,150,112,82,76,104,144]),foot=[(-.10,0),(0,.14),(0,.45),(.9,1)])}
# t: seconds for a stride of an animal with legs 1 m long (it grows with the square root of the length). step: ground covered in one stride, in leg heights
# feet: when each foot lands (front left, front right, hind left, hind right), 0 to 1. duty: share of the stride a foot stays down (front, hind)
# flex: how much the back rounds and stretches, degrees; at: when it is roundest. neck/head: carried higher (+) or lower (-), degrees. low: crouch, share of the leg height
WALK4=[.25,.75,.0,.5];TROT=[0,.5,.5,0]
STYLES={
 'wolf':dict(about='wolf, dog, fox, hyena. Light and level; the gallop opens and closes the whole back',joints=DOG,mouth=1,
   walk=dict(t=.96,step=1.32,feet=WALK4,duty=(.62,.60),flex=2,at=.1,neck=-9,head=5,nod=3),trot=dict(t=.66,step=1.78,feet=TROT,duty=(.42,.40),flex=2.5,at=.1,neck=-13,head=9,nod=1.5),run=dict(t=.46,step=3.5,rock=.4,heave=.7,feet=[0,.17,.68,.56],duty=(.22,.24),flex=21,at=.50,neck=-15,head=8,nod=0)),
 'cat':dict(about='lion, tiger, panther. Low and smooth, shoulder blades roll, long soft steps, very bendy back',joints=CAT,
   walk=dict(t=1.32,step=1.45,feet=[.22,.72,.0,.5],duty=(.66,.64),flex=3,at=.1,neck=-30,head=24,nod=3,low=.11,sway=2.2),trot=dict(t=.84,step=2.0,feet=TROT,duty=(.46,.44),flex=3,at=.1,neck=-26,head=21,nod=1,low=.10),run=dict(t=.50,step=3.9,rock=.5,feet=[0,.12,.63,.55],duty=(.21,.22),flex=30,at=.47,neck=-14,head=8,nod=0)),
 'horse':dict(about='horse, deer, antelope, unicorn. Stiff back, high wrists, the head nods with the walk',joints=HORSE,
   walk=dict(t=1.14,step=1.45,feet=WALK4,duty=(.62,.62),flex=1,at=.1,neck=0,head=0,nod=9),trot=dict(t=.74,step=2.2,feet=TROT,duty=(.40,.40),flex=1,at=.1,neck=2,head=-4,nod=1),run=dict(t=.52,step=3.7,feet=[0,.20,.56,.68],duty=(.24,.24),flex=6,at=.5,neck=-14,head=10,nod=7)),
 'heavy':dict(about='elephant, rhino, ox, big beasts. Pillar legs, always a foot on the ground, slow sway',joints=HEAVY,
   walk=dict(t=1.45,step=1.15,feet=[.22,.72,.0,.5],duty=(.69,.68),flex=1,at=.1,neck=-4,head=0,nod=5,sway=3.2),trot=dict(t=1.05,step=1.5,feet=[.2,.7,.0,.5],duty=(.58,.56),flex=1,at=.1,neck=-2,head=0,nod=4,sway=1.6),run=dict(t=.86,step=1.8,rock=.3,feet=[.2,.7,.0,.5],duty=(.50,.48),flex=2,at=.1,neck=-4,head=2,nod=5,sway=1.2)),
 'bear':dict(about='bear, badger, boar, brute monsters. Rolling walk with both legs of a side almost together, a rocking gallop',joints=change(DOG,elbow=.85,wrist=.85,knee=.8,hock=.7,blade=1.2),
   walk=dict(t=1.28,step=1.3,feet=[.14,.64,.0,.5],duty=(.65,.64),flex=2,at=.1,neck=-26,head=16,nod=6,sway=3.4),trot=dict(t=.86,step=1.7,feet=[.1,.6,.0,.5],duty=(.48,.47),flex=2,at=.1,neck=-12,head=9,nod=3,sway=1.8),run=dict(t=.58,step=2.7,rock=.6,feet=[0,.13,.60,.50],duty=(.28,.30),flex=17,at=.46,neck=-12,head=9,nod=3)),
 'hop':dict(about='rabbit, hare, frog-like beasts. Hind legs push together, the front feet catch one after the other',joints=change(DOG,knee=1.15,hock=1.1),
   walk=dict(t=.92,step=1.5,feet=[0,.09,.44,.45],duty=(.34,.46),flex=22,at=.40,neck=4,head=2,nod=2,low=.04,rock=2.,heave=3.,under=.10),trot=dict(t=.72,step=2.3,feet=[0,.08,.48,.49],duty=(.26,.34),flex=26,at=.42,neck=2,head=2,nod=0,low=.03,rock=2.6,heave=2.2,under=.12),run=dict(t=.50,step=3.7,feet=[0,.08,.53,.55],duty=(.20,.24),flex=31,at=.45,neck=-4,head=6,nod=0,rock=1.7,heave=1.6,under=.10)),
 'bounce':dict(about='cartoon animals, puppies, lambs. Springy, high steps, the head bobs',joints=change(DOG,elbow=1.35,wrist=1.15,knee=1.3,hock=1.2),
   walk=dict(t=.86,step=1.15,feet=TROT,duty=(.46,.46),heave=2.4,flex=3,at=.1,neck=6,head=-2,nod=8),trot=dict(t=.72,step=1.5,feet=TROT,duty=(.33,.33),heave=2.,flex=4,at=.1,neck=6,head=-2,nod=8),run=dict(t=.54,step=2.7,feet=[0,.06,.52,.48],duty=(.22,.22),heave=1.8,rock=1.5,flex=20,at=.46,neck=2,head=2,nod=5)),
 'stalk':dict(about='any hunter that sneaks. Very low, slow, one careful foot at a time, the head still',joints=change(CAT,elbow=1.25,knee=1.2,blade=1.1),
   walk=dict(t=2.2,step=1.15,feet=[.25,.75,.0,.5],duty=(.74,.74),flex=2,at=.1,neck=-26,head=24,nod=0,low=.20,sway=.8),trot=dict(t=1.3,step=1.5,feet=[.25,.75,.0,.5],duty=(.62,.62),flex=2,at=.1,neck=-24,head=22,nod=0,low=.17),run=dict(t=.50,step=3.7,feet=[0,.12,.63,.55],duty=(.22,.22),flex=30,at=.47,neck=-16,head=12,nod=0,low=.05)),
 'undead':dict(about='zombie beasts, sick or hurt animals. Uneven, one leg drags, the head hangs',joints=change(DOG,elbow=.7,wrist=.7,knee=.6,hock=.7),
   walk=dict(t=1.6,step=.95,feet=[.30,.72,.0,.42],duty=(.70,.66),flex=3,at=.3,neck=-30,head=6,nod=9,sway=3,limp=.6),trot=dict(t=1.1,step=1.4,feet=[.24,.66,.0,.42],duty=(.56,.52),flex=4,at=.3,neck=-26,head=6,nod=9,sway=2.4,limp=.5),run=dict(t=.62,step=2.4,feet=[0,.21,.72,.52],duty=(.30,.28),flex=16,at=.5,neck=-20,head=8,nod=6,limp=.35)),
 'sprawl':dict(about='lizard, crocodile, salamander. Legs out to the side, the body and the tail bend from side to side',engine='side',bend=17,walk={},trot={},run={}),
}
MODIFIERS={'speed':'1.2 = 20 % faster steps','stride':'0.8 = shorter steps','bounce':'body goes up and down more or less, 1 is normal','flex':'how much the back bends, 1 is normal','lift':'how high the feet fold up, 1 is normal','crouch':'0.1 = body 10 % of the leg height lower','neck':'degrees, plus = carried higher','sway':'how much the body rolls from side to side, 1 is normal'}

# The other bodies: multipliers on the plain movement (1 = plain). t: length of a step in time, step: length on the ground, lift: height of the feet, low: crouch,
# lean: degrees forward, sway: side to side, arms: swing of the arms, elbow: degrees more bent, bob: up and down, drag: share by which one leg is slower and lower
TWO={
 'plain':dict(about='an ordinary person or creature on two legs'),
 'brute':dict(about='ogre, troll, golem. Slow, wide, rolling, the ground should shake',t=1.35,step=.95,lift=.9,low=.05,lean=9,sway=2.4,arms=.75,elbow=14,bob=1.5),
 'proud':dict(about='knight, king, hero. Upright, long even steps, quiet arms',t=1.08,step=1.08,lift=.9,lean=-3,sway=.7,arms=.8),
 'sneak':dict(about='thief, goblin. Bent knees, long careful steps, hands ready',t=1.55,step=.95,lift=1.5,low=.17,lean=20,sway=.8,arms=.4,elbow=55,bob=.4),
 'zombie':dict(about='zombie, wounded. One leg drags, the body lurches',t=1.6,step=.62,lift=.55,low=.05,lean=13,sway=2.6,arms=.25,elbow=10,drag=.55),
 'bouncy':dict(about='cartoon character, child, imp. Springy steps, big arms',t=.9,step=.9,lift=1.5,sway=1.2,arms=1.5,elbow=25,bob=2.6),
 'bird':dict(about='raptor, ostrich, bird-legged monster. Body level, long quick steps',t=.95,step=1.15,lift=1.35,low=.04,lean=0,sway=.6,arms=.2,elbow=60,bob=.8)}
MANY={
 'spider':dict(about='spider, crab-like monsters. Legs in two groups, a ripple from back to front'),
 'insect':dict(about='ant, beetle. Three feet down, three up, quick and level',t=.72,step=.95,lift=.7,bob=.4,duty=.60),
 'scuttle':dict(about='small fast vermin. Very quick tiny steps, the body hardly moves',t=.42,step=.55,lift=.45,low=.10,bob=.3,duty=.58),
 'creep':dict(about='giant hunter that stalks. Slow, one leg feels its way after the other',t=2.4,step=.95,lift=1.5,low=.14,bob=.6,ripple=1.,duty=.80),
 'tank':dict(about='armoured giant, walking machine. Heavy, the body sinks with each step',t=1.7,step=.9,lift=1.1,bob=3.6,sway=2.2),
 'sprawl':dict(about='lizard or crocodile with many legs. The body and the tail bend from side to side',bend=12,t=1.1,step=1.0)}
NONE={
 'slither':dict(about='snake. The body follows its own track in waves'),
 'swim':dict(about='fish, eel, sea serpent. Small at the head, wide at the tail'),
 'sidewind':dict(about='desert snake. Waves that lift off the ground and travel sideways'),
 'inchworm':dict(about='caterpillar, slug, worm. The back arches up and pushes forward')}
BODIES={'four':STYLES,'two':TWO,'many':MANY,'none':NONE};FIRST={'four':'wolf','two':'plain','many':'spider','none':'slither'}
