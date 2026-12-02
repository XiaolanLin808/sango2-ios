import UIKit

/// Plain subtitle-style table cell (`UITableViewCell.CellStyle.subtitle`).
/// `register(UITableViewCell.self, …)` always uses `.default`, which has no
/// `detailTextLabel`, so the two controllers that need one use this instead.
final class SubtitleCell: UITableViewCell {
    override init(style: UITableViewCell.CellStyle, reuseIdentifier: String?) {
        super.init(style: .subtitle, reuseIdentifier: reuseIdentifier)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }
}
