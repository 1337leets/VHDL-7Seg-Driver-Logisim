// Draws the main circuit of a .circ file to a PNG with Logisim's own drawing code.
// Usage: java -cp logisim.jar Render.java in.circ out.png [scale]
import com.cburch.logisim.circuit.Circuit;
import com.cburch.logisim.circuit.CircuitState;
import com.cburch.logisim.comp.ComponentDrawContext;
import com.cburch.logisim.data.Bounds;
import com.cburch.logisim.file.Loader;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.File;
import java.util.Collections;
import javax.imageio.ImageIO;

public class Render {
    public static void main(String[] args) throws Exception {
        try { run(args); } finally { System.exit(0); }
    }

    static void run(String[] args) throws Exception {
        System.setProperty("java.awt.headless", "true");
        double scale = args.length > 2 ? Double.parseDouble(args[2]) : 1.0;
        var file = new Loader(null).openLogisimFile(new File(args[0]));
        Circuit circ = file.getMainCircuit();
        BufferedImage probe = new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB);
        Bounds b = circ.getBounds(probe.createGraphics()).expand(20);
        int w = (int) Math.ceil(b.getWidth() * scale), h = (int) Math.ceil(b.getHeight() * scale);
        BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setColor(Color.WHITE);
        g.fillRect(0, 0, w, h);
        g.scale(scale, scale);
        g.translate(-b.getX(), -b.getY());
        CircuitState state = new com.cburch.logisim.proj.Project(file).getCircuitState(circ);
        ComponentDrawContext ctx = new ComponentDrawContext(null, circ, state, g, g, true);
        circ.draw(ctx, Collections.emptySet());
        g.dispose();
        ImageIO.write(img, "png", new File(args[1]));
        System.out.println("wrote " + args[1] + " " + w + "x" + h);
    }
}
