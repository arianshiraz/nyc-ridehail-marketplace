# Figures from the tables in output/tables (drawn in R; Python writes the tables).
# Run: Rscript code/figures.R   (from the repository root)
suppressPackageStartupMessages({
  library(ggplot2)
  library(tidyplots)
})

invisible(Sys.setlocale("LC_TIME", "C"))  # English month names whatever the system locale
okabe <- as.vector(unclass(colors_discrete_okabeito))
dir.create("output/figures", showWarnings = FALSE, recursive = TRUE)

# Test 2 event study: congestion-zone zones minus comparison zones, unmatched share, by month
ev <- read.csv("output/tables/test2_eventstudy.csv")
ev$date <- as.Date(paste0(ev$month, "-01"))
p <- ggplot(ev, aes(x = date, y = 100 * coef)) +
  geom_hline(yintercept = 0, colour = "grey50", linewidth = 0.4) +
  geom_vline(xintercept = as.Date("2025-01-05"), colour = okabe[2], linetype = "dashed", linewidth = 0.5) +
  geom_pointrange(aes(ymin = 100 * ci_low, ymax = 100 * ci_high), colour = okabe[5], size = 0.25, linewidth = 0.5) +
  annotate("text", x = as.Date("2025-01-20"), y = 2.3, label = "Fee starts\n5 Jan 2025", hjust = 0, size = 3, colour = okabe[2]) +
  scale_x_date(date_breaks = "3 months", date_labels = "%b\n%Y") +
  labs(x = NULL,
       y = "Difference in unmatched share\n(percentage points, Dec 2024 = 0)",
       title = "Unmatched requests in the congestion zone relative to the rest of the city",
       caption = "Monthly event study, zone and week fixed effects, 95% intervals from zone-clustered errors.\n38 congestion-zone zones, 207 comparison zones; buffer, airports and islands left out.") +
  theme_classic(base_size = 10) +
  theme(plot.title = element_text(size = 10.5, face = "bold"), plot.caption = element_text(hjust = 0, colour = "grey30"))
ggsave("output/figures/fig1_test2_eventstudy.pdf", p, width = 7, height = 4)
ggsave("output/figures/fig1_test2_eventstudy.png", p, width = 7, height = 4, dpi = 200)
cat("figures written\n")

# Test 3: permutation distribution of g1 (exposure shuffled across zones) against the estimate
# and its zone-clustered 95% interval
suppressPackageStartupMessages(library(ggdist))
perm <- read.csv("output/tables/test3_permutation_draws.csv")
m3 <- read.csv("output/tables/test3_main.csv")
m3 <- m3[m3$label == "main (Amendment 3)" & m3$term == "X_x_f", ]
scale <- 1e4  # coefficients shown per 10,000
est <- data.frame(y = "Estimate and\n95% interval",
                  x = scale * m3$coef, lo = scale * (m3$coef - 1.96 * m3$se_cluster),
                  hi = scale * (m3$coef + 1.96 * m3$se_cluster))
p3 <- ggplot() +
  stat_dots(data = perm, aes(x = scale * g1_permuted, y = "Exposure shuffled\nacross zones\n(1,000 draws)"),
            fill = okabe[3], colour = okabe[3], quantiles = 100) +
  geom_pointrange(data = est, aes(x = x, xmin = lo, xmax = hi, y = y), colour = okabe[6], linewidth = 0.7) +
  geom_vline(xintercept = scale * m3$coef, colour = okabe[6], linetype = "dashed", linewidth = 0.4) +
  geom_vline(xintercept = 0, colour = "grey50", linewidth = 0.4) +
  labs(x = "Coefficient on exposure x fuel (unmatched share, x 10,000)", y = NULL,
       title = "Fuel prices and unmatched requests in zones that rely on empty driving",
       caption = paste0("Test 3, January 2022 to December 2024, 256 zones. The estimate (dashed line) exceeds 99.6%\n",
                        "of the permutation draws, but its zone-clustered interval covers zero (bootstrap p = ",
                        sprintf("%.2f", m3$p_wcr_boot), ").")) +
  theme_classic(base_size = 10) +
  theme(plot.title = element_text(size = 10.5, face = "bold"), plot.caption = element_text(hjust = 0, colour = "grey30"),
        plot.title.position = "plot", plot.caption.position = "plot")
ggsave("output/figures/fig2_test3_permutation.pdf", p3, width = 7, height = 3.6)
ggsave("output/figures/fig2_test3_permutation.png", p3, width = 7, height = 3.6, dpi = 200)
cat("figure 2 written\n")

# Maps: study zones for test 2 and exposure for test 3 (TLC taxi zones; Newark Airport, zone 1, not shown)
suppressPackageStartupMessages({ library(sf); library(patchwork); library(ggrepel) })
zones <- st_read("/vsizip/data/raw/tlc_zones/taxi_zones.zip/taxi_zones/taxi_zones.shp", quiet = TRUE)
mz <- read.csv("output/tables/map_zones.csv")
zones <- merge(zones, mz, by.x = "LocationID", by.y = "zone_id")
zones <- zones[zones$LocationID != 1, ]
grp_lab <- c(crz = "Congestion zone (38 zones)", buffer = "Buffer, 60th to 96th St (12)",
             airport = "Airports (JFK, LaGuardia)", excluded_island = "Island zones, left out (3)",
             comparison = "Comparison zones (207)")
zones$grp <- factor(grp_lab[zones$group_amended], levels = grp_lab)
grp_col <- setNames(c(okabe[6], okabe[1], okabe[4], "grey60", "grey90"), grp_lab)
pa <- ggplot(zones) +
  geom_sf(aes(fill = grp), colour = "white", linewidth = 0.08) +
  scale_fill_manual(values = grp_col, name = NULL) +
  labs(title = "A. Who is compared in test 2",
       subtitle = "The $1.50 fee applies to trips that start, end or pass through the congestion zone.\nThe buffer and airports are reported separately.") +
  theme_void(base_size = 9) +
  theme(legend.position = "inside", legend.position.inside = c(0.22, 0.83), legend.key.size = unit(0.35, "cm"),
        plot.title = element_text(face = "bold", size = 10), plot.subtitle = element_text(colour = "grey30"))

zones$exp_bin <- cut(zones$exposure_min, breaks = c(-0.01, 0.5, 1, 2, 3, Inf),
                     labels = c("under 0.5", "0.5 to 1", "1 to 2", "2 to 3", "3 or more"))
exp_col <- c("under 0.5" = "#EAF2F8", "0.5 to 1" = "#B9D6EA", "1 to 2" = "#6FA9D2", "2 to 3" = "#2F7FB8", "3 or more" = okabe[5])
top <- zones[!is.na(zones$exposure_min), ]
top <- top[order(-top$exposure_min), ][1:6, ]
pts <- st_coordinates(st_point_on_surface(st_geometry(top)))
top_df <- data.frame(x = pts[, 1], y = pts[, 2], lab = sprintf("%s\n%.1f min", sub("/.*$", "", top$zone_name), top$exposure_min))
pb <- ggplot(zones) +
  geom_sf(aes(fill = exp_bin), colour = "white", linewidth = 0.08) +
  scale_fill_manual(values = exp_col, na.value = "grey80", name = "Empty minutes per\nmatched request",
                    na.translate = TRUE, labels = c(names(exp_col), "airport or no matches")) +
  geom_text_repel(data = top_df, aes(x = x, y = y, label = lab), size = 2.3, lineheight = 0.9,
                  min.segment.length = 0, box.padding = 0.5, segment.colour = "grey30", seed = 1) +
  labs(title = "B. Reliance on empty driving, used in test 3",
       subtitle = "Sep to Nov 2021. High values mark quiet zones (parks, cemeteries)\nwhose requests are served by cars freed in neighbouring zones.") +
  theme_void(base_size = 9) +
  theme(legend.position = "inside", legend.position.inside = c(0.18, 0.8), legend.key.size = unit(0.35, "cm"),
        plot.title = element_text(face = "bold", size = 10), plot.subtitle = element_text(colour = "grey30"))

pm <- (pa | pb) + plot_annotation(
  caption = paste("NYC Taxi and Limousine Commission taxi zones; Newark Airport not shown. Panel B: request-weighted mean minutes of",
                  "empty travel per matched request\nin the matching model (travel weight 1/10, 2021 travel times). Across zones, exposure falls as requests rise",
                  "(correlation with log requests -0.72)."),
  theme = theme(plot.caption = element_text(hjust = 0, size = 7.5, colour = "grey30")))
ggsave("output/figures/fig3_maps.pdf", pm, width = 11, height = 6.2, bg = "white")
ggsave("output/figures/fig3_maps.png", pm, width = 11, height = 6.2, dpi = 200, bg = "white")
cat("figure 3 written\n")

# Test 4 (descriptive): driver pay and base fare per mile against the petrol price, New York
t4 <- read.csv("output/tables/test4_monthly.csv")
t4$date <- as.Date(paste0(t4$month, "-01"))
long <- rbind(data.frame(date = t4$date, value = t4$nyc_fare_per_mile_all, series = "Base fare per mile"),
              data.frame(date = t4$date, value = t4$nyc_pay_per_mile_all, series = "Driver pay per mile"))
rules <- data.frame(date = as.Date(c("2022-03-01", "2023-02-01", "2024-03-01")),
                    lab = c("Pay floor +5.3%", "+6.39%", "+3.49%"))
halted <- as.Date("2022-12-19")
top <- ggplot(long, aes(date, value, colour = series)) +
  geom_vline(data = rules, aes(xintercept = date), colour = "grey55", linewidth = 0.4) +
  geom_vline(xintercept = halted, colour = "grey55", linetype = "dashed", linewidth = 0.4) +
  annotate("text", x = rules$date + 12, y = 5.95, label = rules$lab, hjust = 0, size = 2.6, colour = "grey30") +
  annotate("text", x = halted + 12, y = 3.4, label = "+23.9% planned,\nhalted by court", hjust = 0, size = 2.6, colour = "grey30") +
  geom_line(linewidth = 0.8) + geom_point(size = 0.9) +
  scale_colour_manual(values = c(okabe[5], okabe[6]), name = NULL) +
  scale_y_continuous(labels = scales::dollar) +
  labs(x = NULL, y = "Dollars per mile", title = "Uber and Lyft in New York: pay and fares per mile kept rising after petrol prices fell") +
  theme_classic(base_size = 10) +
  theme(legend.position = "top", legend.justification = "left", plot.title = element_text(face = "bold", size = 10.5),
        plot.title.position = "plot")
bottom <- ggplot(t4, aes(date, fuel_nyc)) +
  geom_line(colour = okabe[1], linewidth = 0.8) + geom_point(colour = okabe[1], size = 0.9) +
  scale_y_continuous(labels = scales::dollar) +
  labs(x = NULL, y = "Petrol, $ per gallon") +
  theme_classic(base_size = 10)
p4 <- (top / bottom) + plot_layout(heights = c(2, 1)) + plot_annotation(
  caption = paste("Monthly totals of all Uber and Lyft trips (section 4 filter): driver pay and base fare divided by trip miles. Petrol: EIA weekly New York City",
                  "\nregular retail price, monthly mean. Vertical lines: changes in the TLC minimum pay rates; the increase planned for 19 December 2022 did not take effect.",
                  "\nThe planned Chicago comparison could not be retrieved."),
  theme = theme(plot.caption = element_text(hjust = 0, size = 7.5, colour = "grey30")))
ggsave("output/figures/fig4_test4_pay_fuel.pdf", p4, width = 8, height = 5.6, bg = "white")
ggsave("output/figures/fig4_test4_pay_fuel.png", p4, width = 8, height = 5.6, dpi = 200, bg = "white")
cat("figure 4 written\n")

# Test 1: who paid the congestion fee, change per liable trip with 95% intervals
t1 <- read.csv("output/tables/test1_main.csv")
lab1 <- c(rider_total = "Rider's total", base_fare = "Base fare", driver_pay = "Driver pay",
          margin = "Platform spread\n(base fare minus driver pay)")
t1$outcome <- factor(lab1[t1$outcome], levels = rev(lab1))
t1$company <- factor(t1$company, levels = c("Uber", "Lyft"))
t1$lo <- t1$coef - 1.96 * t1$se_cluster
t1$hi <- t1$coef + 1.96 * t1$se_cluster
p5 <- ggplot(t1, aes(coef, outcome)) +
  geom_vline(xintercept = 0, colour = "grey50", linewidth = 0.4) +
  geom_vline(xintercept = 1.5, colour = okabe[6], linetype = "dashed", linewidth = 0.5) +
  geom_col(aes(fill = outcome == "Rider's total"), width = 0.62) +
  geom_errorbar(aes(xmin = lo, xmax = hi), width = 0.18, orientation = "y", colour = "grey20", linewidth = 0.4) +
  geom_text(aes(label = sprintf("%+.2f", coef), x = pmax(hi, 0) + 0.12), hjust = 0, size = 3) +
  scale_fill_manual(values = c(`TRUE` = okabe[5], `FALSE` = okabe[3]), guide = "none") +
  facet_wrap(~company, ncol = 2) +
  scale_x_continuous(labels = scales::dollar, limits = c(-0.3, 4.9), breaks = 0:4) +
  labs(x = "Change per liable trip after 5 January 2025", y = NULL,
       title = "Riders paid more than the $1.50 fee; Uber kept most of the rise in its base fare",
       caption = paste("Liable trips (pickup or drop-off in the congestion zone) against other trips, zone-pair and week fixed effects, January 2024 to",
                       "\nDecember 2025; 95% intervals from errors clustered by pickup zone. Dashed line: the $1.50 fee, the rise in the rider's total",
                       "\nunder full pass-through.")) +
  theme_classic(base_size = 10) +
  theme(plot.title = element_text(size = 10.5, face = "bold"), plot.title.position = "plot",
        plot.caption = element_text(hjust = 0, colour = "grey30"), plot.caption.position = "plot",
        strip.background = element_blank(), strip.text = element_text(face = "bold", hjust = 0))
ggsave("output/figures/fig5_test1_incidence.pdf", p5, width = 7, height = 3.8)
ggsave("output/figures/fig5_test1_incidence.png", p5, width = 7, height = 3.8, dpi = 200)
cat("figure 5 written\n")
