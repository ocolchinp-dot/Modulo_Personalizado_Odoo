{
    "name": "POS Restaurant Waitlist",
    "version": "19.0.1.0.0",
    "summary": "Manage a restaurant waitlist before assigning a table",
    "category": "Sales/Point of Sale",
    "author": "Adolfo",
    "depends": ["pos_restaurant"],
    "data": [
        "security/ir.model.access.csv",
        "data/restaurant_waitlist_sequence.xml",
        "views/restaurant_waitlist_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_restaurant_waitlist/static/src/**/*",
        ],
    },
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
