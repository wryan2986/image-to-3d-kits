"""The voxel robot. Numbers read off the front (x) and side (y) picture in their own dots; X, Y, Z turn them into the figure's sizes."""
import json,os
S=955;X=lambda p:p/S;Y=lambda p:(p-650)/S;Z=lambda p:(1965-p)/S
P=[]
def pc(name,mat,shapes,**k): k.setdefault('step',.003);P.append(dict(name=name,material=mat,shapes=shapes,**k))
def b(x0,x1,y0,y1,z0,z1,n=None,**k): # x: dots from the middle, + = the figure's left. y: dots of the side picture. z: dots from the top
    q=dict(type='blocks',**{'from':[X(x0),Y(y0),Z(z1)],'to':[X(x1),Y(y1),Z(z0)]},**k)
    if n: q['count']=n
    return q
M=dict(mirror=True)
# antenna
pc('tip','red',[b(-59,59,627,746,55,167,[2,2,2])]);pc('stem','dark',[b(-36,36,655,725,165,287,[1,1,2])]);pc('stembase','cream',[b(-64,64,625,753,285,341,[2,2,1])])
# head
pc('cap','teal',[b(-181,181,481,847,338,374,[6,6,1])])
pc('crown','teal',[b(-183,183,397,884,369,432,[6,8,1]),b(-280,-183,612,776,369,432,[2,3,1]),b(183,280,612,776,369,432,[2,3,1])])
pc('crownedge','cream',[b(183,281,433,612,366,431,[2,3,1]),b(183,281,776,880,366,431,[2,2,1])],mirror=True)
pc('frame','cream',[b(-294,294,397,502,430,498,[10,2,1]),b(-294,294,397,502,765,825,[10,2,1]),b(-294,-236,397,502,498,765,[1,2,4]),b(236,294,397,502,498,765,[1,2,4])])
pc('screen','dark',[b(-236,236,402,460,498,765,[8,1,4])])
pc('eyes','yellow',[b(60,177,399,430,570,690,[2,1,2])],mirror=True)
pc('skull','teal',[b(-281,281,500,884,430,825,[9,6,6])])
pc('skullside','teal',[b(240,309,503,882,424,792,[1,7,6])],mirror=True)
pc('earpad','teal',[b(300,354,561,825,546,727,[1,5,3]),b(300,354,615,771,496,770,[1,3,5])],mirror=True)
pc('ear','cream',[b(350,403,615,771,546,722,[1,3,3])],mirror=True)
# neck and trunk
pc('neck','cream',[b(-60,60,550,722,815,925,[2,3,2])]);pc('neckside','teal',[b(60,125,541,700,815,925,[1,2,2])],mirror=True)
c=[-141,-81,-24,33,91,144];r=[918,993,1050,1110,1171,1232]
cell=lambda i,j,k,l,y0:b(c[i],c[j],y0,560,r[k],r[l],[j-i,1,l-k])
pc('chest','teal',[cell(0,5,0,1,484),cell(0,1,1,2,484),cell(4,5,1,2,484),cell(2,4,2,3,470)])
pc('belly','cream',[cell(1,4,1,2,471),cell(0,2,2,3,471),cell(4,5,2,3,471),cell(0,5,3,5,471)])
pc('trunk','teal',[b(-140,140,540,784,920,1235,[5,4,5]),b(-232,232,560,740,1000,1108,[8,3,2])])
pc('strap','dark',[b(140,210,502,786,929,1235,[1,5,5]),b(140,210,506,760,872,931,[1,4,1])],mirror=True)
pc('belt','teal',[b(-142,147,464,793,1229,1355,[5,5,2]),b(-235,-140,470,790,1229,1353,[2,5,2]),b(140,235,470,790,1229,1353,[2,5,2])])
# arms
pc('shoulder','teal',[b(208,331,545,747,920,1040,[2,3,2],turn=[0,4,0])],mirror=True)
pc('upperarm','cream',[b(251,349,585,710,1010,1210,[2,2,4],turn=[0,-28,0])],mirror=True)
pc('forearm','teal',[b(298,446,566,725,1166,1290,[2,2,2],turn=[0,-27,0])],mirror=True)
def pr(o,y0,y1,n=2): # a cube pulled out of shape, n deep
    d=(y1-y0)/n;return [dict(type='plate',outline=[[X(x-650),Z(z)] for x,z in o],at=[0,Y(y0+d*(i+.5)),0],thick=d/S+.0008,round=.006) for i in range(n)]
pc('hand','dark',[b(359,485,573,710,1286,1352,[2,2,1],turn=[0,-27,0]),
 *pr([[1100,1268],[1148,1290],[1176,1326],[1176,1382],[1113,1382],[1113,1340]],573,710),*pr([[1113,1381],[1176,1381],[1176,1440],[1113,1440]],573,710),
 *pr([[1003,1308],[1042,1366],[1028,1378],[1026,1398],[966,1398],[966,1352]],573,710),*pr([[966,1396],[1012,1391],[1055,1391],[1055,1455],[998,1455]],573,710)],mirror=True)
# legs: they lean a little, out and forward at the foot
pc('thigh','cream',[b(72,206,550,700,1345,1500,[2,2,3],lean=[-.016,-.014])],mirror=True)
pc('knee','teal',[b(58,236,533,727,1489,1572,[3,3,1])],mirror=True)
pc('shin','cream',[b(94,228,567,713,1568,1674,[2,2,2],lean=[-.009,-.006])],mirror=True)
pc('bootop','teal',[b(54,281,531,771,1659,1757,[4,4,1])],mirror=True)
pc('boot','teal',[b(54,314,466,774,1743,1893,[4,5,2])],mirror=True)
pc('toe','cream',[b(62,314,402,468,1832,1893,[4,1,1])],mirror=True);pc('sole','cream',[b(54,314,402,775,1890,1965,[4,6,1])],mirror=True)
# backpack: heights and widths from the redrawn back picture
B=lambda half,top,low,y0,y1,n:b(-half*S/699,half*S/699,y0,y1,1965-(1437-top)*S/699,1965-(1437-low)*S/699,n)
pc('pack','orange',[B(202,638,682,786,908,[10,2,1]),B(202,680,812,784,916,[10,2,3]),B(244,670,767,787,880,[12,2,2]),B(166,810,857,786,916,[8,2,1]),B(158,855,902,774,906,[7,2,1]),B(109,682,812,910,936,[5,1,3]),B(68,682,812,910,951,[3,1,3])])
mat=lambda c,d,l,**k:dict(like='plain',rough=.8,spec=.12,seam=1.,colour=c,dark=d,light=l,cavity=.6,edge=.2,**k)
js=dict(scale=2.,ambient=.8,depth=.6,pictures=float(os.environ.get('PIC','0')),light='flat',glow=float(os.environ.get('GLOW','.12')),materials=dict(teal=mat('#039389','#04534F','#1DB8AC'),cream=mat('#F1DDB4','#B79A68','#FFF1D2'),dark=mat('#1E5455','#0C2C2E','#357476'),red=mat('#EF2F17','#8E1408','#FF5A3E'),yellow=mat('#FFEB05','#C9A800','#FFF87A',glow=1.),orange=mat('#F97F05','#A84E00','#FF9D35')),pieces=P)
json.dump(js,open(os.path.dirname(os.path.abspath(__file__))+'/figure.json','w'),indent=0)
