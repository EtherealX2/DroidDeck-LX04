package com.lx04deck.app;

import org.json.JSONObject;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Broadcasts UDP discovery packet on LAN to find running LX04Deck PC hosts.
 */
public class DiscoveryClient {

    public static class HostOffer {
        public final String name;
        public final String host;
        public final int port;

        public HostOffer(String name, String host, int port) {
            this.name = name;
            this.host = host;
            this.port = port;
        }

        @Override
        public String toString() {
            return name + " (" + host + ":" + port + ")";
        }
    }

    public interface Callback {
        void onResult(List<HostOffer> hosts);
    }

    public static void discoverAsync(int discoveryPort, Callback callback) {
        Thread t = new Thread(() -> {
            List<HostOffer> result = new ArrayList<>();
            Set<String> seen = new HashSet<>();
            DatagramSocket sock = null;
            try {
                sock = new DatagramSocket();
                sock.setBroadcast(true);
                sock.setSoTimeout(1200);
                byte[] req = "DROIDDECK_DISCOVER".getBytes(StandardCharsets.UTF_8);
                DatagramPacket pkt = new DatagramPacket(
                        req, req.length, InetAddress.getByName("255.255.255.255"), discoveryPort);
                sock.send(pkt);

                long deadline = System.currentTimeMillis() + 1400;
                byte[] buf = new byte[1024];
                while (System.currentTimeMillis() < deadline) {
                    try {
                        DatagramPacket resp = new DatagramPacket(buf, buf.length);
                        sock.receive(resp);
                        String text = new String(resp.getData(), 0, resp.getLength(), StandardCharsets.UTF_8);
                        JSONObject obj = new JSONObject(text);
                        String respType = obj.optString("type");
                        if ("DROIDDECK_OFFER".equals(respType) || "LX04DECK_OFFER".equals(respType)) {
                            String host = obj.optString("host", resp.getAddress().getHostAddress());
                            int port = obj.optInt("port", 18191);
                            String name = obj.optString("name", "PC");
                            String key = host + ":" + port;
                            if (!seen.contains(key)) {
                                seen.add(key);
                                result.add(new HostOffer(name, host, port));
                            }
                        }
                    } catch (Exception timeout) {
                        break;
                    }
                }
            } catch (Exception ignored) {
            } finally {
                if (sock != null) sock.close();
            }
            callback.onResult(result);
        }, "LX04Discover");
        t.setDaemon(true);
        t.start();
    }
}
