"""Finds the points of faces and hands with Google MediaPipe, for computers that are no Mac. Same names and files as landmarks.swift and handpoints.swift.
   env/python finder.py face|hand FOLDER_OF_THE_MODELS picture.png ..."""
import sys,json,os
import numpy as np
FACE=dict(leye=[33,160,158,133,153,144],reye=[263,387,385,362,380,373],lbrow=[70,105,107,55,52,46],rbrow=[300,334,336,285,282,276],nose=[197,198,98,97,2,326,327,420],crest=[168,197,195,4,98,327],olips=[40,39,37,0,267,269,270,291,321,405,17,181,91,61],ilips=[81,13,311,402,14,178],mid=[168,197,195,4,2,0,13,14,17,152],lpup=[468],rpup=[473])
OVAL=[356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127]
SW=dict(leye='reye',reye='leye',lbrow='rbrow',rbrow='lbrow',lpup='rpup',rpup='lpup')
HAND=['wrist']+[f+str(k) for f in 'timrl' for k in range(1,5)] # MediaPipe counts them in the same order
def read(mp,p):
    a=np.asarray(mp.Image.create_from_file(p).numpy_view());return np.ascontiguousarray(a[...,:3])
def arc(P,n):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];return np.stack([np.interp(np.linspace(0,d[-1],n),d,P[:,k]) for k in(0,1)],1)
def tries(I,pads=(0,.3)):
    """the picture as it is, with margin, mirrored: what to look at, how to get back"""
    bg=np.median(I[:12].reshape(-1,3),0).astype(np.uint8)
    for p in pads:
        for mir in(0,1):
            q=int(p*I.shape[0]);P=np.empty((I.shape[0]+2*q,I.shape[1]+2*q,3),np.uint8);P[:]=bg;P[q:q+I.shape[0],q:q+I.shape[1]]=I;yield np.ascontiguousarray(P[:,::-1] if mir else P),q,mir
def back(L,P,q,mir):
    h,w=P.shape[:2];a=np.array([[l.x*w,l.y*h] for l in L]);a[:,0]=w-a[:,0] if mir else a[:,0];return a-q
def face(det,mp,I):
    for P,q,mir in tries(I):
        r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=P))
        if not r.face_landmarks: continue
        a=back(r.face_landmarks[0],P,q,mir);f={(SW.get(n,n) if mir else n):a[i].tolist() for n,i in FACE.items()}
        if mir: # mirrored back: the lists run the other way round
            for n in('nose','olips','ilips','crest'): f[n]=mirror(n,f[n])
        o=a[OVAL];f['contour']=arc(o[::-1] if mir else o,17).tolist();f['yaw']=0.;return [f]
    return []
def mirror(n,p):
    q=dict(nose=[0,7,6,5,4,3,2,1],olips=[6,5,4,3,2,1,0,13,12,11,10,9,8,7],ilips=[2,1,0,5,4,3],crest=[0,1,2,3,5,4])[n];return [p[i] for i in q]
def hands(det,mp,I):
    best=[]
    for P,q,mir in tries(I):
        r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=P));o=[]
        for L,H in zip(r.hand_landmarks,r.handedness): a=back(L,P,q,mir);s=float(H[0].score);o.append(dict({n:[float(x),float(y),s] for n,(x,y) in zip(HAND,a)},score=s,side='?'))
        if sum(h['score'] for h in o)>sum(h['score'] for h in best): best=o
        if len(best)>0 and best[0]['score']>.8: break
    return best
def main(what,models,files):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision as V
    o=lambda n:mpt.BaseOptions(model_asset_buffer=open(os.path.join(models,n),'rb').read())
    if what=='face': det=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=o('face_landmarker.task'),num_faces=1,min_face_detection_confidence=.1,min_face_presence_confidence=.1))
    else: det=V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(base_options=o('hand_landmarker.task'),num_hands=4,min_hand_detection_confidence=.15,min_hand_presence_confidence=.15))
    for p in files:
        I=read(mp,p);h,w=I.shape[:2]
        if what=='face': json.dump(dict(w=w,h=h,faces=face(det,mp,I),bodies=[]),open(p[:-4]+'.json','w'))
        else: json.dump(dict(w=w,h=h,hands=hands(det,mp,I)),open(p[:-4]+'.hand.json','w'))
if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
