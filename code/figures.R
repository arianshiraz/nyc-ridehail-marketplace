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
