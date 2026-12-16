# Categories inside categories

A category can have a parent: `parent_id`, an id or `null`, in the API when creating, editing and
reading. Without it a new category is at the top.

- At most three levels. Going deeper is the field error `too_deep` for `parent_id`, and putting a
  category under itself or its own descendant is `cycle`. Moving a category moves everything below it.
- Names only have to be unique within the same parent.
- A category with subcategories cannot be deleted: `has_children` (409).
- In the summary, each category also gets `parent_id` and `total_with_children`, which adds everything
  below it. A category without expenses of its own is listed when something below it has some. The
  order stays the same.
- The expense filter `category_id` also finds expenses in the categories below.
