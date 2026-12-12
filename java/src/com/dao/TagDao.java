package com.dao;

import com.model.Tag;
import com.util.AppException;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;

public class TagDao {
    private final Connection con;

    public TagDao(Connection con) {
        this.con = con;
    }

    // LEFT JOIN so that tags used by no entry still appear, with a count of 0.
    public ArrayList<Tag> listWithCounts(int userId) throws SQLException {
        String sql = "SELECT t.id, t.name, COUNT(jt.journal_id) AS entry_count "
                + "FROM tags t LEFT JOIN journal_tags jt ON jt.tag_id = t.id "
                + "WHERE t.user_id = ? GROUP BY t.id, t.name ORDER BY t.name";
        ArrayList<Tag> list = new ArrayList<>();
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    list.add(new Tag(rs.getInt("id"), rs.getString("name"), rs.getInt("entry_count")));
                }
            }
        }
        return list;
    }

    // The entries stay; ON DELETE CASCADE removes only their links to this tag.
    public void delete(int userId, int tagId) throws SQLException, AppException {
        try (PreparedStatement ps = con.prepareStatement("DELETE FROM tags WHERE id = ? AND user_id = ?")) {
            ps.setInt(1, tagId);
            ps.setInt(2, userId);
            if (ps.executeUpdate() == 0) {
                throw new AppException("You have no tag with that number.");
            }
        }
    }
}
