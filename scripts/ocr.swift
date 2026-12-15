import Foundation
import Vision
import AppKit
// usage: ocr <root> <outjson>
let root = URL(fileURLWithPath: CommandLine.arguments[1])
let out = URL(fileURLWithPath: CommandLine.arguments[2])
var result: [[String: String]] = []
let fm = FileManager.default
let en = fm.enumerator(at: root, includingPropertiesForKeys: nil)!
var files: [URL] = []
for case let u as URL in en where u.pathExtension.lowercased() == "png" || u.pathExtension.lowercased() == "jpg" { files.append(u) }
files.sort { $0.path < $1.path }
for u in files {
  guard let img = NSImage(contentsOf: u), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
  let req = VNRecognizeTextRequest()
  req.recognitionLevel = .accurate
  req.usesLanguageCorrection = true
  req.recognitionLanguages = ["en-US", "ru-RU"]
  try? VNImageRequestHandler(cgImage: cg).perform([req])
  let lines = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }
  result.append(["file": String(u.path.dropFirst(root.path.count + 1)), "text": lines.joined(separator: "\n")])
}
let data = try! JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
try! data.write(to: out)
print("ocr'd", result.count)
