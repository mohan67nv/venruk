public class Vuln {
    void query(String user) {
        // EXPECT: CC-JVA-001
        stmt.executeQuery("SELECT * FROM users WHERE id=" + user);
    }
}
