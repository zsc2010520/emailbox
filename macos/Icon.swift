import AppKit

for n in [16,32,128,256,512] {
    for scale in [1,2] {
        let side = n * scale
        let bitmap = NSBitmapImageRep(bitmapDataPlanes:nil, pixelsWide:side, pixelsHigh:side, bitsPerSample:8, samplesPerPixel:4, hasAlpha:true, isPlanar:false, colorSpaceName:.deviceRGB, bytesPerRow:0, bitsPerPixel:0)!
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep:bitmap)
        let factor = CGFloat(side)/1024
        NSGraphicsContext.current!.cgContext.scaleBy(x:factor,y:factor)
        let base = NSBezierPath(roundedRect:NSRect(x:82,y:82,width:860,height:860), xRadius:194,yRadius:194)
        NSGradient(starting:NSColor(srgbRed:0.08,green:0.22,blue:0.73,alpha:1), ending:NSColor(srgbRed:0.1,green:0.76,blue:1,alpha:1))!.draw(in:base,angle:70)
        NSColor.white.setFill()
        NSBezierPath(roundedRect:NSRect(x:209,y:299,width:606,height:426),xRadius:62,yRadius:62).fill()
        let fold = NSBezierPath()
        fold.move(to:NSPoint(x:200,y:665))
        fold.line(to:NSPoint(x:475,y:470))
        fold.curve(to:NSPoint(x:549,y:470),controlPoint1:NSPoint(x:500,y:453),controlPoint2:NSPoint(x:524,y:453))
        fold.line(to:NSPoint(x:824,y:665))
        fold.lineWidth=37
        NSColor(srgbRed:0.09,green:0.48,blue:0.91,alpha:1).setStroke()
        fold.stroke()
        let file = "icon_\(n)x\(n)" + (scale == 2 ? "@2x" : "") + ".png"
        try bitmap.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:CommandLine.arguments[1]).appendingPathComponent(file))
    }
}
