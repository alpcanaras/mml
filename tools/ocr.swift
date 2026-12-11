// Text recognition with Apple's Vision framework (macOS built-in).
// Usage: ocr <image> [x y w h]     (optional crop, in pixels, top-left origin)
// Prints one JSON object per line: whole strings and every single character,
// with boxes in pixels of the full image (top-left origin).
import AppKit
import Foundation
import Vision

let args = CommandLine.arguments
guard args.count >= 2, let img = NSImage(contentsOfFile: args[1]),
      var cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("usage: ocr <image> [x y w h]\n".data(using: .utf8)!)
    exit(1)
}
var ox = 0.0, oy = 0.0
if args.count == 6, let x = Double(args[2]), let y = Double(args[3]),
   let w = Double(args[4]), let h = Double(args[5]),
   let crop = cg.cropping(to: CGRect(x: x, y: y, width: w, height: h)) {
    cg = crop; ox = x; oy = y
}
let W = Double(cg.width), H = Double(cg.height)

func box(_ r: CGRect) -> [Double] {   // Vision: normalized, bottom-left origin
    [ox + r.minX * W, oy + (1 - r.maxY) * H, r.width * W, r.height * H]
}

let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
req.minimumTextHeight = 0.01
try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])

var out: [[String: Any]] = []
for obs in req.results ?? [] {
    guard let cand = obs.topCandidates(1).first else { continue }
    let s = cand.string
    if let b = try? cand.boundingBox(for: s.startIndex..<s.endIndex)?.boundingBox {
        out.append(["kind": "text", "text": s, "conf": cand.confidence, "box": box(b)])
    }
    var i = s.startIndex
    while i < s.endIndex {
        let j = s.index(after: i)
        let ch = String(s[i..<j])
        if ch != " ", let b = try? cand.boundingBox(for: i..<j)?.boundingBox {
            out.append(["kind": "char", "text": ch, "conf": cand.confidence, "box": box(b)])
        }
        i = j
    }
}
for o in out {
    let d = try JSONSerialization.data(withJSONObject: o)
    print(String(data: d, encoding: .utf8)!)
}
