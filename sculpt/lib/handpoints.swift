// handpoints IN.png ... : the 21 joints of every hand in a picture (Apple Vision), written next to it as IN.hand.json
import Foundation
import Vision
import AppKit
let J:[(String,VNHumanHandPoseObservation.JointName)]=[("wrist",.wrist),("t1",.thumbCMC),("t2",.thumbMP),("t3",.thumbIP),("t4",.thumbTip),("i1",.indexMCP),("i2",.indexPIP),("i3",.indexDIP),("i4",.indexTip),("m1",.middleMCP),("m2",.middlePIP),("m3",.middleDIP),("m4",.middleTip),("r1",.ringMCP),("r2",.ringPIP),("r3",.ringDIP),("r4",.ringTip),("l1",.littleMCP),("l2",.littlePIP),("l3",.littleDIP),("l4",.littleTip)]
for p in CommandLine.arguments.dropFirst(){
  guard let im=NSImage(contentsOfFile:p),let cg=im.cgImage(forProposedRect:nil,context:nil,hints:nil) else {print("no picture",p);continue}
  let r=VNDetectHumanHandPoseRequest();r.maximumHandCount=4
  try? VNImageRequestHandler(cgImage:cg,options:[:]).perform([r])
  var o:[[String:Any]]=[]
  for h in r.results ?? []{ var d:[String:Any]=["score":h.confidence,"side":h.chirality == .left ? "left":h.chirality == .right ? "right":"?"]
    for (n,j) in J{ if let q=try? h.recognizedPoint(j){ d[n]=[q.location.x*Double(cg.width),(1-q.location.y)*Double(cg.height),Double(q.confidence)] } }
    o.append(d) }
  let s=try! JSONSerialization.data(withJSONObject:["w":cg.width,"h":cg.height,"hands":o]);try! s.write(to:URL(fileURLWithPath:p.replacingOccurrences(of:".png",with:".hand.json")));print(p.split(separator:"/").last!,o.count,"hands",o.map{"\($0["side"]!) \($0["score"]!)"})
}
