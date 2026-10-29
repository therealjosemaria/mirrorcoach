// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "MirrorCoachBridge",
    platforms: [.iOS(.v17)],
    products: [.library(name: "MirrorCoachBridge", targets: ["MirrorCoachBridge"])],
    targets: [.target(name: "MirrorCoachBridge")]
)
