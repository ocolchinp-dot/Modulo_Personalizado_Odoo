/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { FloorScreen } from "@pos_restaurant/app/screens/floor_screen/floor_screen";
import { WaitlistPopup } from "@pos_restaurant_waitlist/app/components/waitlist_popup/waitlist_popup";

patch(FloorScreen.prototype, {
    openWaitlistPopup() {
        this.dialog.add(WaitlistPopup, {});
    },
});
