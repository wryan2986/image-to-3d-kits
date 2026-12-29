import sys;sys.path.insert(0,'lib')
from words import *
# every item is measured from the pictures. Change numbers here, add pieces, run it again

mat('head'      ,'skin'    ,'#FBDED0','#35252B','#FDEEE4')
mat('hair'      ,'hair'    ,'#E1D1E0','#726372','#F6EBF3')
mat('ponytail'  ,'hair'    ,'#BEADC5','#BEADC5','#BEADC5',all=True)
mat('leaves'    ,'cloth'   ,'#E6B87C','#E6B87C','#E6B87C',all=True)
mat('ribbon'    ,'cloth'   ,'#383A58','#0C0B15','#745F6A')
mat('coat'      ,'cloth'   ,'#D1BCCB','#221D26','#F3E9F0')
mat('collar'    ,'cloth'   ,'#EABE85','#242431','#FBDEA9')
mat('sleeves'   ,'cloth'   ,'#EEE4EC','#3F3A41','#F6EAF1')
mat('cuffs'     ,'cloth'   ,'#3C3E5A','#16151C','#F7CE93')
mat('gloves'    ,'cloth'   ,'#EFDFE0','#39363D','#F9F2F7')
mat('skirt'     ,'cloth'   ,'#EEE3EB','#3A3A57','#F5E8F0')
mat('lining'    ,'cloth'   ,'#262F51','#191D2C','#F5C48A')
mat('trousers'  ,'cloth'   ,'#383449','#17141F','#3D3A50')
mat('strap'     ,'leather' ,'#463945','#09070B','#F6D39B')
mat('sash'      ,'cloth'   ,'#A53043','#481320','#BA404F')
mat('sash end'  ,'cloth'   ,'#AC3446','#46161F','#F1C389')
mat('belt'      ,'leather' ,'#453944','#160B11','#A17861')
mat('buckle'    ,'metal'   ,'#C99E6B','#160C10','#FCE9B4')
mat('tassel'    ,'cloth'   ,'#E3B781','#332721','#FBD5A1')
mat('boots'     ,'leather' ,'#3A364C','#18151C','#E9BD85')
mat('soles'     ,'leather' ,'#3B3A4E','#0E0C10','#EEBC80')

# everything on the trunk between the neck and the red sash: white coat front and back, blue lapels, white shirt and dark bodice, without the collars and the sleeves
pc('coat','coat',[body('coat.f')],item='coat',step=.0035,picture='animeclean')
# both white sleeves from the shoulder to the cuffs with their ornaments
pc('sleeves L','sleeves',[join_to(limb('sleeves.fL','sleeves.s1',up=0.02,down=0.04,along=['cuffs'],under=['cuffs']),'coat')],item='sleeves',step=.004,picture='animeclean')
pc('sleeves R','sleeves',[join_to(limb('sleeves.fR','sleeves.s1',up=0.02,down=0.04,along=['cuffs'],under=['cuffs']),'coat')],item='sleeves',step=.004,picture='animeclean')
# both white gloves and the bit of wrist above them
pc('gloves L','gloves',[solid('gloves.fL','gloves.s1')],item='gloves',step=.004,picture='animeclean')
pc('gloves R','gloves',[solid('gloves.fR','gloves.s1')],item='gloves',step=.004,picture='animeclean')
# the long open skirt of the white coat below the red sash with its golden rims and blue corners, only its outer side
pc('skirt','skirt',[loose('skirt')],item='skirt',step=.004,picture='animeclean')
# dark trousers from the waist to the knee and the points of the vest below the sash, without the thigh strap
pc('trousers','trousers',[tuck(body('trousers.f',z=[1.037,1.283],up=0.1,round_end=True,down=.05),'coat',0.999),body('trousers.f',x=[0,.7],z=[0.651,1.117],down=0.03),body('trousers.f',x=[-.7,0],z=[0.651,1.117],down=0.03)],melt=.08,item='trousers',picture='animeclean')
# both tall dark boots from the knee down to the ankle and foot, also in the side view, with their golden trim and straps, without the soles and heels
pc('boots L','boots',[body('boots.fL',down=0.03)],item='boots',step=.005,picture='animeclean')
pc('boots R','boots',[body('boots.fR',down=0.03)],item='boots',step=.005,picture='animeclean')
# the thin soles and the high heels of the boots
pc('soles L','soles',[body('soles.fL',up=0.03)],item='soles',step=.0035,picture='animeclean')
pc('soles R','soles',[body('soles.fR',up=0.03)],item='soles',step=.0035,picture='animeclean')
# the long ponytail behind the head: all its locks down to their tips, without the ribbon
pc('ponytail','ponytail',[loose('ponytail')],picture='animelocks-ponytail',step=.004,outline=False)
# the golden leaf ornament in the hair
pc('leaves','leaves',[loose('leaves')],picture='animelocks-leaves',step=.004,outline=False)
# the dark blue hair ribbon with both hanging ends and their golden tips
pc('ribbon','ribbon',[hang('ribbon.f',thick=0.012)],item='ribbon',step=.004,picture='animeclean')
# the wide flared outer collar round the neck with its golden rim
pc('collar','collar',[loose('collar')],item='collar',step=.004,picture='animeclean')
# both wide dark blue cuffs with golden rim and buttons
pc('cuffs','cuffs',layer(['sleeves L', 'sleeves R'],'cuffs',0.016,puff=0.013),item='cuffs',step=.004,picture='animeclean')
# the dark blue inner side of the coat skirt, seen behind the legs
pc('lining','lining',[loose('lining')],step=.004,outline=False)
# the brown strap with its buckle round one thigh
pc('strap','strap',layer(['trousers'],'strap',0.012,puff=0.01),item='strap',step=.004,picture='animeclean')
# the red sash wound round the waist with its knot, without the hanging end
pc('sash','sash',layer(['coat'],'sash',0.02,puff=0.016),item='sash',step=.004,picture='animeclean')
# the hanging end of the red sash with its golden ornament and fringe
pc('sash end','sash end',[hang('sash end.f',thick=0.02)],item='sash end',step=.004,picture='animeclean')
# the brown belt round the waist, without its buckle
pc('belt','belt',layer(['sash', 'coat'],'belt',0.014,puff=0.011),item='belt',step=.004,picture='animeclean')
# the golden belt buckle at the waist
pc('buckle','buckle',[loop('buckle.f1',['belt'],[-0.0398, 1.3033, 0.0341, 0.0218, -0.2629, 5.0, 0.0059]),loop('buckle.f2',['belt'],[0.1695, 1.6618, 0.0098, 0.0172, 0.3249, 2.0, 0.0054])]+plates(['belt'],'buckle',0.012,skip=['buckle.f1', 'buckle.f2', 'buckle.s1']),item='buckle',outline=False,step=.0022,picture='animeclean')
# the golden tassel with its cord
pc('tassel','tassel',[solid('tassel.f')],item='tassel',step=.004,picture='animeclean')

join('animeknight_head')
save(depth=.3,glow=.75,ink=dict(wide=.005,colour='#1E1828',**{'not':[]}))
