package com.dao;

import com.model.JournalEntry;
import com.util.AppException;
import java.io.BufferedWriter;
import java.io.FileWriter;
import java.io.IOException;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;

public class JournalDao {
    // GROUP_CONCAT folds an entry's tag names into one column; LEFT JOIN keeps entries without tags.
    private static final String SELECT_ENTRIES =
            "SELECT e.id, e.title, e.content, e.created_at, GROUP_CONCAT(t.name ORDER BY t.name SEPARATOR ', ') AS tags "
            + "FROM journal e "
            + "LEFT JOIN journal_tags jt ON jt.journal_id = e.id "
            + "LEFT JOIN tags t ON t.id = jt.tag_id ";

    private final Connection con;

    public JournalDao(Connection con) {
        this.con = con;
    }

    public void add(int userId, String title, String content, String tagsText) throws SQLException {
        int entryId;
        String sql = "INSERT INTO journal (user_id, title, content) VALUES (?, ?, ?)";
        try (PreparedStatement ps = con.prepareStatement(sql, Statement.RETURN_GENERATED_KEYS)) {
            ps.setInt(1, userId);
            ps.setString(2, title);
            ps.setString(3, content);
            ps.executeUpdate();
            try (ResultSet keys = ps.getGeneratedKeys()) {
                keys.next();
                entryId = keys.getInt(1);
            }
        }

        for (String name : tagsText.split(",")) {
            name = name.trim().toLowerCase();
            if (!name.isEmpty()) {
                attachTag(userId, entryId, name);
            }
        }
    }

    // Reuses the tag if the user already has one with this name.
    private void attachTag(int userId, int entryId, String tagName) throws SQLException {
        try (PreparedStatement ps = con.prepareStatement("INSERT IGNORE INTO tags (user_id, name) VALUES (?, ?)")) {
            ps.setInt(1, userId);
            ps.setString(2, tagName);
            ps.executeUpdate();
        }
        String link = "INSERT IGNORE INTO journal_tags (journal_id, tag_id) "
                + "SELECT ?, id FROM tags WHERE user_id = ? AND name = ?";
        try (PreparedStatement ps = con.prepareStatement(link)) {
            ps.setInt(1, entryId);
            ps.setInt(2, userId);
            ps.setString(3, tagName);
            ps.executeUpdate();
        }
    }

    public ArrayList<JournalEntry> list(int userId, String search) throws SQLException {
        String sql = SELECT_ENTRIES + "WHERE e.user_id = ? AND (e.title LIKE ? OR e.content LIKE ?) "
                + "GROUP BY e.id ORDER BY e.created_at DESC";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            ps.setString(2, "%" + search + "%");
            ps.setString(3, "%" + search + "%");
            return readEntries(ps);
        }
    }

    public JournalEntry get(int userId, int entryId) throws SQLException, AppException {
        String sql = SELECT_ENTRIES + "WHERE e.user_id = ? AND e.id = ? GROUP BY e.id";
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            ps.setInt(2, entryId);
            ArrayList<JournalEntry> found = readEntries(ps);
            if (found.isEmpty()) {
                throw new AppException("You have no entry with that number.");
            }
            return found.get(0);
        }
    }

    public void delete(int userId, int entryId) throws SQLException, AppException {
        try (PreparedStatement ps = con.prepareStatement("DELETE FROM journal WHERE id = ? AND user_id = ?")) {
            ps.setInt(1, entryId);
            ps.setInt(2, userId);
            if (ps.executeUpdate() == 0) {
                throw new AppException("You have no entry with that number.");
            }
        }
    }

    public int exportToFile(int userId, String fileName) throws SQLException, IOException {
        ArrayList<JournalEntry> entries = list(userId, "");
        try (BufferedWriter writer = new BufferedWriter(new FileWriter(fileName))) {
            for (JournalEntry entry : entries) {
                writer.write(entry.getCreatedAt() + "  " + entry.getTitle() + "  [" + entry.getTags() + "]");
                writer.newLine();
                writer.write(entry.getContent());
                writer.newLine();
                writer.newLine();
            }
        }
        return entries.size();
    }

    private ArrayList<JournalEntry> readEntries(PreparedStatement ps) throws SQLException {
        ArrayList<JournalEntry> list = new ArrayList<>();
        try (ResultSet rs = ps.executeQuery()) {
            while (rs.next()) {
                String tags = rs.getString("tags");
                list.add(new JournalEntry(rs.getInt("id"), rs.getString("title"), rs.getString("content"),
                        rs.getString("created_at"), tags == null ? "" : tags));
            }
        }
        return list;
    }
}
