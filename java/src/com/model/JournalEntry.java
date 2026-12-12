package com.model;

public class JournalEntry extends Entity {
    private final String title;
    private final String content;
    private final String createdAt;
    private final String tags;

    public JournalEntry(int id, String title, String content, String createdAt, String tags) {
        super(id);
        this.title = title;
        this.content = content;
        this.createdAt = createdAt;
        this.tags = tags;
    }

    public String getTitle() {
        return title;
    }

    public String getContent() {
        return content;
    }

    public String getCreatedAt() {
        return createdAt;
    }

    public String getTags() {
        return tags;
    }

    @Override
    public void show() {
        System.out.println(getId() + ". " + createdAt + "  " + title + "  [" + tags + "]");
    }

    public void showFull() {
        show();
        System.out.println();
        System.out.println(content);
    }
}
