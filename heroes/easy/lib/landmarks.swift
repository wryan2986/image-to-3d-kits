import Vision
import AppKit
for p in CommandLine.arguments.dropFirst() {
  guard let im=NSImage(contentsOfFile:p), let cg=im.cgImage(forProposedRect:nil,context:nil,hints:nil) else {continue}
  let W=Double(cg.width),H=Double(cg.height); let h=VNImageRequestHandler(cgImage:cg,options:[:])
  let r=VNDetectFaceLandmarksRequest(); let b=VNDetectHumanBodyPoseRequest(); try? h.perform([r,b])
  var out:[String:Any]=["w":W,"h":H]; var fs:[[String:Any]]=[]
  for f in r.results ?? [] { guard let l=f.landmarks else {continue}; var d:[String:Any]=[:]
    let g:[(String,VNFaceLandmarkRegion2D?)]=[("contour",l.faceContour),("leye",l.leftEye),("reye",l.rightEye),("lbrow",l.leftEyebrow),("rbrow",l.rightEyebrow),("nose",l.nose),("crest",l.noseCrest),("olips",l.outerLips),("ilips",l.innerLips),("lpup",l.leftPupil),("rpup",l.rightPupil),("mid",l.medianLine)]
    for (n,q) in g { if let q=q { d[n]=q.pointsInImage(imageSize:CGSize(width:W,height:H)).map{[Double($0.x),H-Double($0.y)]} } }
    d["yaw"]=f.yaw?.doubleValue ?? 0; fs.append(d) }
  out["faces"]=fs; var bs:[[String:[Double]]]=[]
  for o in b.results ?? [] { var d:[String:[Double]]=[:]; if let pts=try? o.recognizedPoints(.all) { for (k,v) in pts where v.confidence>0.1 { d[k.rawValue.rawValue]=[Double(v.location.x)*W,H-Double(v.location.y)*H,Double(v.confidence)] } }; bs.append(d) }
  out["bodies"]=bs
  let js=try! JSONSerialization.data(withJSONObject:out); let o=p.replacingOccurrences(of:".png",with:".json"); try! js.write(to:URL(fileURLWithPath:o)); print((p as NSString).lastPathComponent,"faces",fs.count,"bodies",bs.count)
}
