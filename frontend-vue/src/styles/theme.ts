import type { GlobalThemeOverrides } from "naive-ui";

export const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: "#7EC8A3",
    primaryColorHover: "#69B591",
    primaryColorPressed: "#5A9E7E",
    primaryColorSuppl: "#69B591",
    infoColor: "#8BB8D0",
    successColor: "#7EC8A3",
    warningColor: "#F0C17A",
    errorColor: "#E88B8B",
    borderRadius: "10px",
    fontSize: "14px",
    fontFamily:
      '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif',
  },
  Button: {
    borderRadiusMedium: "10px",
    borderRadiusSmall: "8px",
    borderRadiusLarge: "12px",
    textColorPrimary: "#FFFFFF",
    textColorHoverPrimary: "#FFFFFF",
    fontWeight: "600",
  },
  Card: {
    borderRadius: "16px",
    paddingMedium: "24px",
    paddingSmall: "16px",
    titleFontSizeMedium: "16px",
    borderColor: "#EDF2EF",
  },
  Input: {
    borderRadius: "10px",
    borderFocus: "#7EC8A3",
    boxShadowFocus: "0 0 0 2px rgba(126, 200, 163, 0.18)",
    borderHover: "#B8D8C8",
  },
  Select: {
    peers: {
      InternalSelection: {
        borderRadius: "10px",
        borderFocus: "#7EC8A3",
        boxShadowFocus: "0 0 0 2px rgba(126, 200, 163, 0.18)",
      },
    },
  },
  Tag: {
    borderRadius: "10px",
  },
  Modal: {
    borderRadius: "16px",
  },
  Menu: {
    borderRadius: "10px",
    itemTextColorHorizontalInverted: "#6B8277",
    itemTextColorHoverHorizontalInverted: "#1A2E24",
    itemTextColorActiveHorizontalInverted: "#7EC8A3",
    itemColorActiveHorizontalInverted: "#E8F5EE",
    itemColorHoverHorizontalInverted: "#F0F4F2",
    itemIconColorActiveHorizontalInverted: "#7EC8A3",
    itemIconColorHoverHorizontalInverted: "#5A9E7E",
    itemIconColorInactiveHorizontalInverted: "#99ADA3",
  },
  Layout: {
    siderColor: "#F0F4F2",
    headerColor: "rgba(255, 255, 255, 0.8)",
    footerColor: "#F5F7F6",
  },
  Switch: {
    railColorActive: "#7EC8A3",
  },
  Slider: {
    fill: "#7EC8A3",
    fillHover: "#69B591",
  },
  Upload: {
    draggerBorder: "#DDE5E0",
    draggerBorderHover: "#7EC8A3",
    draggerColor: "#FBFCFB",
  },
  DataTable: {
    borderRadius: "12px",
    thColor: "#F5F7F6",
    tdColorHover: "#F5F7F6",
  },
  Tabs: {
    tabTextColorActiveLine: "#7EC8A3",
    tabTextColorHoverLine: "#69B591",
    barColor: "#7EC8A3",
  },
  Form: {
    labelTextColor: "#1A2E24",
    labelFontWeight: "600",
  },
  Notification: {
    borderRadius: "12px",
  },
  Message: {
    borderRadius: "10px",
  },
  Dialog: {
    borderRadius: "16px",
    titleFontSize: "18px",
  },
  Dropdown: {
    borderRadius: "10px",
  },
};
