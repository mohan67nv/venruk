// CC-JVA-001 — SQL concat in execute
public class VulnerableController {
    void query(String userId) throws Exception {
        java.sql.Connection conn = null;
        conn.createStatement().executeQuery("SELECT * FROM users WHERE id = " + userId);
    }

    String password = "hardcoded-java-secret-value";
}
