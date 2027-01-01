# Independent calculation from the weighted ranks and the residual variance of
# an additive two-way ANOVA on those scores. Quade (1979), Conover (1999,
# pp. 373-380) and NIST Dataplot's QUADE TEST. Only base R is needed.
# Usage: Rscript --vanilla quade_independent.R SALES_CSV OUTPUT_CSV

quade_scores <- function(x) {
  stopifnot(is.matrix(x), is.numeric(x), all(is.finite(x)),
            nrow(x) >= 2L, ncol(x) >= 2L)
  within <- t(apply(x, 1L, rank, ties.method = "average"))
  weights <- rank(apply(x, 1L, function(row) diff(range(row))),
                  ties.method = "average")
  scores <- sweep(within - (ncol(x) + 1) / 2, 1L, weights, "*")
  list(within = within, weights = weights, scores = scores)
}

quade_pairs <- function(x) {
  b <- nrow(x)
  k <- ncol(x)
  stopifnot(!is.null(colnames(x)), !anyDuplicated(colnames(x)))
  ranked <- quade_scores(x)
  scores <- ranked$scores
  # R stores the columns consecutively. There is one score per block and brand.
  design <- data.frame(score = as.vector(scores),
                       block = factor(rep(seq_len(b), times = k)),
                       brand = factor(rep(colnames(x), each = b), levels = colnames(x)))
  fit <- stats::lm(score ~ block + brand, data = design)
  df <- stats::df.residual(fit)
  mse <- sum(stats::residuals(fit)^2) / df
  stopifnot(df == (b - 1L) * (k - 1L), is.finite(mse), mse > 0)
  se <- sqrt(2 * mse / b)
  means <- colMeans(scores)
  indices <- combn(seq_len(k), 2L)
  t <- abs(means[indices[1L, ]] - means[indices[2L, ]]) / se
  raw <- 2 * stats::pt(t, df, lower.tail = FALSE)
  adjusted <- stats::p.adjust(raw, method = "BH")
  pairs <- paste(colnames(x)[indices[1L, ]], colnames(x)[indices[2L, ]], sep = "-")
  list(table = data.frame(case = pairs, t = t, p_raw = raw, p_bh = adjusted),
       weights = ranked$weights, totals = colSums(scores),
       A2 = sum(scores^2), B = b * sum(means^2), df = df, mse = mse,
       se_totals = b * se)
}

if (sys.nframe() == 0L) {
  args <- commandArgs(trailingOnly = TRUE)
  stopifnot(length(args) == 2L)
  x <- as.matrix(read.csv(args[1L], check.names = FALSE))
  stopifnot(nrow(x) == 7L, identical(colnames(x), LETTERS[1:5]))
  result <- quade_pairs(x)
  cat(R.version.string, "\n")
  cat("Block-range ranks:", result$weights, "\nTreatment score sums:", result$totals, "\n")
  cat(sprintf("A2=%.17g B=%.17g residual SS=%.17g df=%d MSE=%.17g SE of total difference=%.17g\n",
              result$A2, result$B, result$A2 - result$B, result$df, result$mse, result$se_totals))
  print(stats::quade.test(x))
  # Preserve double precision for comparisons with Python, not just printed decimals.
  table <- result$table
  table[-1L] <- lapply(table[-1L], function(column) sprintf("%.17g", column))
  write.table(table, args[2L], sep = ",", row.names = FALSE, quote = FALSE)
}
