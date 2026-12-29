// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import XCTest

@MainActor
final class SceneTests: XCTestCase {
    let app = XCUIApplication(bundleIdentifier: "SCENE_PROBE_BUNDLE")
    let device = XCUIDevice.shared

    func save(_ screenshot: XCUIScreenshot, _ name: String) {
        let item = XCTAttachment(screenshot: screenshot)
        item.name = name
        item.lifetime = .keepAlways
        add(item)
    }

    // Check an interior point in the real screenshot, independent of Java's log.
    func expect(_ name: String, _ rgb: Int, x: CGFloat = 0.1, y: CGFloat = 0.36) {
        let deadline = Date().addingTimeInterval(8)
        repeat {
            let shot = XCUIScreen.main.screenshot()
            let image = shot.image.cgImage!
            let area = CGRect(x: CGFloat(image.width) * x, y: CGFloat(image.height) * y, width: 3, height: 3)
            let context = CGContext(data: nil, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4,
                                    space: CGColorSpaceCreateDeviceRGB(),
                                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.draw(image.cropping(to: area)!, in: CGRect(x: 0, y: 0, width: 1, height: 1))
            let pixel = context.data!.assumingMemoryBound(to: UInt8.self)
            if (0..<3).allSatisfy({ abs(Int(pixel[$0]) - ((rgb >> (16 - 8 * $0)) & 255)) < 45 }) {
                save(shot, name)
                return
            }
            if Date() >= deadline {
                save(shot, name + "-timeout")
                XCTFail("Missing \(name), RGB \(pixel[0]) \(pixel[1]) \(pixel[2])")
                return
            }
            Thread.sleep(forTimeInterval: 0.25)
        } while true
    }

    func modal(_ name: String) {
        // The red panel is 256 points wide, with a 180-point button in its middle.
        expect(name, 0xff0000, x: 0.5 + 108 / app.frame.width, y: 0.51)
    }

    func tap() {
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.515)).tap()
    }

    func cycle() {
        device.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 6) || app.state == .runningBackgroundSuspended)
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 8))
    }

    func rotate(_ orientation: UIDeviceOrientation) {
        device.orientation = orientation
        // XCTest can acknowledge the orientation before UIKit resizes the app.
        let deadline = Date().addingTimeInterval(8)
        repeat {
            let frame = app.frame
            if (frame.width > frame.height) == orientation.isLandscape { return }
            Thread.sleep(forTimeInterval: 0.2)
        } while Date() < deadline
        XCTFail("App did not rotate to \(orientation)")
    }

    func testDialogs() {
        device.orientation = .portrait
        app.activate()
        modal("init")
        tap()
        expect("initial", 0x00ff00)
        expect("constructor", 0x0000ff, x: 0.5, y: 0.27)

        cycle()
        modal("restore")
        cycle()
        modal("resumed")
        rotate(.landscapeLeft)
        save(XCUIScreen.main.screenshot(), "landscape")
        rotate(.portrait)
        modal("portrait")
        tap()
        expect("returned", 0xffff00)
        expect("cached", 0x0000ff, x: 0.5, y: 0.27)
        tap()
        expect("interaction", 0xff00ff)

        cycle()
        modal("nonblocking")
        tap()
        expect("dismissed", 0xffff00)
        cycle()
        expect("normal", 0x00ffff)
    }
}
